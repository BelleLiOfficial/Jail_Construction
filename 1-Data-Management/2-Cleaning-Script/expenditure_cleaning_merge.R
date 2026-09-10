# Add county government expanditure data from the Government Finance Database to the jail construction data
library(data.table)
library(readr)
library(here)

# ---- Load and convert by reference -------------------------
load(here("1-Data-Management", "1-Dataset","government_finance.rda"))
ls()
county_finance <- setDT(da37641.0001)

# ---- Columns to keep ---------------------------------------
id <- c("YEAR4", "NAME", "FIPS_CODE_STATE", "FIPS_COUNTY", "POPULATION")

dt <- c(
  # carceral
  "CORRECT_TOTAL_EXP",
  "CORRECT_DIRECT_EXP", "CORRECT_CURRENT_EXP",
  "CORRECT_CAP_OUTLAY", "CORRECT_CONSTRUCT",
  # police
  "POLICE_PROT_TOTAL_EXP",
  # judicial
  "JUDICIAL_TOTAL_EXPEND",
  # health
  "HEALTH_TOTAL_EXPEND",
  # hospital
  "TOTAL_HOSPITAL_TOTAL_EXP", 
  # housing and community development
  "HOUS___COM_TOTAL_EXP",
  # Elementary and Secondary Education
  "ELEM_EDUC_TOTAL_EXP",
  # park and recreation
  "PARKS___REC_TOTAL_EXP",
  # public welfare
  "PUBLIC_WELF_TOTAL_EXP",
  # medicaid
  "WELF_VEND_PMTS_MEDICAL",
  # denominator and debt
  "GENERAL_EXPENDITURE",
  "DIRECT_GENERAL_EXPEND", "GENERAL_CURRENT_EXPEND", 
  "GENERAL_CAPITAL_OUTLAY", "GENERAL_CONSTRUCTION",
  # Long-term debt outstanding at the end of the fiscal year. The balance still owed. 
  "TOTAL_LTD_OUT",
  # Long-term debt issued during the fiscal year. New borrowing.
  "TOTAL_LTD_ISSUED"
)

keep <- c(id, dt)

# Check for name mismatches before subsetting.
setdiff(keep, names(county_finance))

# subset to keep
county_finance_clean <- county_finance[, ..keep]

# ---- Build a FIPS and merge with construction data with covariates--------
county_finance_clean[, fips := paste0(sprintf("%02d", as.integer(FIPS_CODE_STATE)),
                                sprintf("%03d", as.integer(FIPS_COUNTY)))]

setkey(county_finance_clean, fips, YEAR4)

county_finance_clean <- county_finance_clean[YEAR4 >= 2002 & YEAR4 <= 2022]

jail_construction_covariates <- read_csv("jail_construction_covariates.csv")
full_dt <- merge(jail_construction_covariates, county_finance_clean, by = "fips")

# ---- Per capita and budget shares --------------------------
# 1. attach the deflator (a csv with two columns: YEAR4 and defl)
defl <- read_csv("price_deflator.csv")
setDT(defl)
setnames(defl, c("YEAR4", "defl"))
defl[, YEAR4 := as.integer(substr(YEAR4, 1, 4))]
full_dt <- merge(full_dt, defl, by = "YEAR4", all.x = TRUE)
setDT(full_dt)
full_dt[, n_year := .N, by = fips]

# 2. filter to only counties that have complete data or no gap more than one year
setorder(full_dt, fips, YEAR4)
full_dt <- full_dt[n_year > 9]
complete_dt <- full_dt[, if (max(diff(YEAR4)) <= 2) .SD, by = fips]
uniqueN(complete_dt$fips)

# 3. Interpolate missing years for counties with one-year gaps
setorder(complete_dt, fips, YEAR4)

interp_vars <- c(dt, "POPULATION")

complete_dt[, (interp_vars) := lapply(.SD, function(x) {
  approx(
    x = YEAR4,
    y = x,
    xout = YEAR4,
    rule = 1
  )$y
}), by = fips, .SDcols = interp_vars]

# 3.5 investigate the NAs in expenditure data 

nas <- complete_dt[
  complete_dt[, rowSums(is.na(.SD)) > 0, .SDcols = dt]
]

nas[, c("fips", "YEAR4", dt), with = FALSE] # they all lack correction expenditure data for 2022

# 4. turn nominal dollars into real dollars
real_names <- paste0(dt, "_real")
setDT(complete_dt)
complete_dt[, (real_names) := lapply(.SD, function(x) x / (defl / 100)),
        .SDcols = dt]

# 5. divide by population
pc_names <- paste0(real_names, "_pc")

complete_dt[, (pc_names) := lapply(.SD, function(x)
  fifelse(POPULATION > 0, x * 1000 / POPULATION, NA_real_)),
  .SDcols = real_names]

# 6. share of the county's total spending
exp_real_names <- c( "CORRECT_TOTAL_EXP_real", "CORRECT_DIRECT_EXP_real", "CORRECT_CURRENT_EXP_real", "CORRECT_CAP_OUTLAY_real",  "CORRECT_CONSTRUCT_real",       
                     "POLICE_PROT_TOTAL_EXP_real", "JUDICIAL_TOTAL_EXPEND_real", "HEALTH_TOTAL_EXPEND_real", "TOTAL_HOSPITAL_TOTAL_EXP_real", "HOUS___COM_TOTAL_EXP_real",    
                     "ELEM_EDUC_TOTAL_EXP_real", "PARKS___REC_TOTAL_EXP_real", "PUBLIC_WELF_TOTAL_EXP_real", "WELF_VEND_PMTS_MEDICAL_real")
share_names <- paste0(exp_real_names, "_share")

complete_dt[, (share_names) := lapply(.SD, function(x) x / GENERAL_EXPENDITURE_real),
        .SDcols = exp_real_names]

fwrite(complete_dt, here("1-Data-Management", "1-Dataset","jail_construction_cov_exp_2002_2022.csv"))

