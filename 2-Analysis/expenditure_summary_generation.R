# County baseline expenditure data (2002) by jail-construction outcome
# Groups: Defeated | Pending | Passed - Jail Expansion | Passed - New Jail

library(data.table)
library(here)

jail_construction_cov_exp_2002_2022 <- fread("1-Data-Management/1-Dataset/jail_construction_cov_exp_2002_2022.csv")
dt <- jail_construction_cov_exp_2002_2022[YEAR4 == 2002]

out <- here("4-Tables", "jail_group_expanditure_summary.csv")

cont <- c(
  CORRECT_TOTAL_EXP_real = "Carceral Expenditure (1k$)",
  CORRECT_TOTAL_EXP_real_pc = "Carceral Expenditure per capita ($)",
  
  POLICE_PROT_TOTAL_EXP_real = "Police Expenditure (1k$)",
  POLICE_PROT_TOTAL_EXP_real_pc = "Police Expenditure per capita ($)",
  
  JUDICIAL_TOTAL_EXPEND_real = "Judicial Expenditure (1k$)",
  JUDICIAL_TOTAL_EXPEND_real_pc = "Judicial Expenditure per capita ($)",
  
  HEALTH_TOTAL_EXPEND_real = "Health Expenditure (1k$)",
  HEALTH_TOTAL_EXPEND_real_pc = "Health Expenditure per capita ($)",
  
  TOTAL_HOSPITAL_TOTAL_EXP_real = "Hospital Expenditure (1k$)",
  TOTAL_HOSPITAL_TOTAL_EXP_real_pc = "Hospital Expenditure per capita ($)",
  
  HOUS___COM_TOTAL_EXP_real = "Housing & Community Development Expenditure (1k$)",
  HOUS___COM_TOTAL_EXP_real_pc = "Housing & Community Development Expenditure per capita ($)",
  
  ELEM_EDUC_TOTAL_EXP_real = "Elementary & Secondary Education Expenditure (1k$)",
  ELEM_EDUC_TOTAL_EXP_real_pc = "Elementary & Secondary Education Expenditure per capita ($)",
  
  PARKS___REC_TOTAL_EXP_real = "Parks & Recreation Expenditure (1k$)",
  PARKS___REC_TOTAL_EXP_real_pc = "Parks & Recreation Expenditure per capita ($)",
  
  PUBLIC_WELF_TOTAL_EXP_real = "Public Welfare Expenditure (1k$)",
  PUBLIC_WELF_TOTAL_EXP_real_pc = "Public Welfare Expenditure per capita ($)",
  
  WELF_VEND_PMTS_MEDICAL_real = "Medicaid Expenditure (1k$)",
  WELF_VEND_PMTS_MEDICAL_real_pc = "Medicaid Expenditure per capita ($)",
  
  TOTAL_REVENUE_real = "Total County Revenue (1k$)",
  TOTAL_REVENUE_real_pc = "Total County Revenue per capita ($)",
  
  TOTAL_IG_REVENUE_real = "Intergovernmental Revenue (1k$)",
  TOTAL_IG_REVENUE_real_pc = "Intergovernmental Revenue per capita ($)",
  
  TOTAL_LTD_OUT_real = "Long-term Debt Outstanding (1k$)",
  TOTAL_LTD_OUT_real_pc = "Long-term Debt Outstanding per capita ($)",
  
  TOTAL_LTD_ISSUED_real = "Long-term Debt Issued (1k$)",
  TOTAL_LTD_ISSUED_real_pc = "Long-term Debt Issued per capita ($)"
)

groups <- c("Defeated", "Pending",
            "Passed - Jail Expansion", "Passed - New Jail")

# Clean and create groups
dt[, names(dt) := lapply(.SD, \(x) if (is.character(x)) trimws(x) else x)]
dt[, group := factor(fifelse(status == "Passed",
                             paste("Passed -", first_project), status),
                     groups)]

panel_n <- dt[!is.na(group), .N, group]
dt[, (names(cont)) := lapply(.SD, as.numeric), .SDcols = names(cont)]

fmt_p <- \(p) ifelse(p < .001, "< 0.001", sprintf("%.3f", p))

# Continuous variables
x <- melt(
  dt,
  id.vars = "group",
  measure.vars = names(cont),
  variable.name = "var",
  value.name = "value",
  na.rm = TRUE
)

ct <- x[, {
  q <- quantile(value, c(.5, .25, .75))
  .(cell = sprintf("%.1f [%.1f, %.1f]", q[1], q[2], q[3]))
}, by = .(var, group)]

ct <- dcast(ct, var ~ group, value.var = "cell", fill = "--")

ct[x[, .(p = fmt_p(kruskal.test(value ~ group)$p.value)), by = var],
   p := i.p, on = "var"]

ct[, `:=`(
  variable = cont[var],
  level = "Median [IQR]",
  var = NULL
)]

# Counts + save
counts <- data.table(
  variable = c("Counties"),
  level = "n",
  rbind(
    formatC(table(dt$group)[groups], big.mark = ",")
  ),
  p = ""
)

tab <- rbind(counts, ct, fill = TRUE)
setcolorder(tab, c("variable", "level", groups, "p"))

fwrite(tab, out)