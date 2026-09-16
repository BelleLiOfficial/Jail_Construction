# ---------------------------------------------------------------------------
# Add 2000 decennial's urbanicity, population, region, SES covariates,
# and jail population rate to the jail construction data.
# ---------------------------------------------------------------------------

library(readr)
library(tidycensus)
library(data.table)
library(here)

jail_expansion_new_jail_clean <- fread(
  here("1-Data-Management/1-Dataset/jail_expansion_new_jail_clean.csv")
)
setDT(jail_expansion_new_jail_clean)

urbanicity_codes <- fread(
  here("1-Data-Management/1-Dataset/NCHSurb-rural-codes.csv")
)
setDT(urbanicity_codes)

incarceration_trends <- fread(
  here("1-Data-Management/1-Dataset/incarceration_trends_county.csv")
)
setDT(incarceration_trends)

# Make existing FIPS variables character and force 5 digits
jail_expansion_new_jail_clean[
  , fips := sprintf("%05d", as.integer(fips))
]

incarceration_trends[
  , county_fips := sprintf("%05d", as.integer(county_fips))
]


# --- pull from census ----------------------------------------------------

v1 <- setDT(load_variables(2000, "sf1", cache = TRUE))

sf1 <- setDT(
  get_decennial(
    "county",
    year = 2000,
    sumfile = "sf1",
    output = "wide",
    variables = c(
      pop_2000  = "P001001",
      white     = "P004005",   # not Hispanic, white alone
      black     = "P004006",   # not Hispanic, Black alone
      hispanic  = "P004002"    # Hispanic or Latino, total
    )
  )
)

# ensure GEOID is a 5-character string
sf1[, GEOID := sprintf("%05d", as.integer(GEOID))]


v3 <- setDT(load_variables(2000, "sf3", cache = TRUE))

sf3 <- setDT(
  get_decennial(
    "county",
    year = 2000,
    sumfile = "sf3",
    output = "wide",
    variables = c(
      median_hh_income    = "P053001",
      unemployment_male  = "P043007",
      unemployment_female = "P043014",
      male_labor_force    = "P043003",
      female_labor_force  = "P043010",
      pov_d               = "P087001",
      pov_n               = "P087002"
    )
  )
)

# ensure GEOID is a 5-character string
sf3[, GEOID := sprintf("%05d", as.integer(GEOID))]


# --- assemble ------------------------------------------------------------

sf3[, NAME := NULL]

census2000 <- sf3[sf1, on = "GEOID"]

setnames(census2000, "GEOID", "fips")

# Keep FIPS explicitly as character
census2000[, fips := sprintf("%05d", as.integer(fips))]

census2000[, `:=`(
  unemployment_rate = (unemployment_male + unemployment_female) /
    (male_labor_force + female_labor_force),
  poverty_rate  = pov_n / pov_d,
  black_rate    = black / pop_2000,
  hispanic_rate = hispanic / pop_2000,
  poc_rate      = (pop_2000 - white) / pop_2000
)]

census2000 <- census2000[
  , .(
    fips,
    pop_2000,
    median_hh_income,
    unemployment_rate,
    poverty_rate,
    black_rate,
    hispanic_rate,
    poc_rate
  )
]


# --- merge onto urbanicity and pull region info -------------------------

region <- data.table(
  state = c(state.abb, "DC"),
  region = c(as.character(state.region), "South")
)

region[region == "North Central", region := "Midwest"]

urbanicity_codes <- merge(
  urbanicity_codes,
  region,
  by.x = "ST_ABBREV",
  by.y = "state"
)

# Build county FIPS directly as a 5-character string
urbanicity_codes[
  , fips := sprintf(
    "%02d%03d",
    as.integer(STFIPS),
    as.integer(CTYFIPS)
  )
]

urbanicity_codes <- urbanicity_codes[
  , .(fips, CODE2006, region)
]

# Both fips variables are now character
census_urban <- merge(
  urbanicity_codes,
  census2000,
  by = "fips"
)

setnames(census_urban, "CODE2006", "urbanicity")

lookup <- c(
  "1" = "Large Central Metro",
  "2" = "Large Fringe Metro",
  "3" = "Medium Metro",
  "4" = "Small Metro",
  "5" = "Micropolitan",
  "6" = "Noncore"
)

census_urban[, urbanicity := lookup[as.character(urbanicity)]]


# --- merge onto jail population and jail rated capacity --------

jail_2000 <- incarceration_trends[
  year == 2000,
  .(county_fips, total_jail_pop, jail_rated_capacity)
]

setnames(jail_2000, "county_fips", "fips")

# enforce character, 5-digit FIPS
jail_2000[, fips := sprintf("%05d", as.integer(fips))]

census_urban_jail_incarceration <- merge(
  census_urban,
  jail_2000,
  by = "fips",
  all.x = TRUE
)

census_urban_jail_incarceration[
  , jail_incar_pct_2000 := total_jail_pop / pop_2000 * 100
]

setnames(
  census_urban_jail_incarceration,
  "total_jail_pop",
  "total_jail_pop_2000"
)

setnames(
  census_urban_jail_incarceration,
  "jail_rated_capacity",
  "jail_rated_capacity_2000"
)

# --- merge onto jail construction data ----------------------------------

# Reconfirm FIPS formatting before final merge
jail_expansion_new_jail_clean[
  , fips := sprintf("%05d", as.integer(fips))
]

census_urban_jail_incarceration[
  , fips := sprintf("%05d", as.integer(fips))
]

# LEFT JOIN: keep every row in jail_expansion_new_jail_clean
combined <- merge(
  jail_expansion_new_jail_clean,
  census_urban_jail_incarceration,
  by = "fips",
  all.x = TRUE,
  sort = FALSE
)

fwrite(
  combined,
  here("1-Data-Management/1-Dataset/jail_construction_cov.csv")
)


