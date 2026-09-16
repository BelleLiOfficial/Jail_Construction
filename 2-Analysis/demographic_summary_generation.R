library(data.table)
library(here)

dt <- fread(here("1-Data-Management", "1-Dataset",
                 "jail_construction_cov_2002_2022.csv"),
            colClasses = list(character = "fips"))

out <- here("4-Tables", "jail_group_demograohic_summary_with_exp_data.csv")

cont <- c(
  pop_2000 = "Population, 2000",
  median_hh_income = "Median household income ($)",
  poverty_rate = "Poverty rate",
  unemployment_rate = "Unemployment rate",
  black_rate = "Black residents (proportion)",
  hispanic_rate = "Hispanic residents (proportion)",
  poc_rate = "Residents of color (proportion)",
  total_jail_pop_2000 = "Jail population, 2000",
  jail_incar_pct_2000 = "Jail incarceration percentage, 2000 (%)",
  jail_rated_capacity_2000 = "Jail rated capacity, 2000",
  first_year = "Year of first project"
)

cats <- c(
  urbanicity = "Urbanicity (NCHS 2006)",
  region = "Census region"
)

groups <- c("Defeated", "Pending",
            "Passed - Jail Expansion", "Passed - New Jail")

# Clean and create groups
dt[, names(dt) := lapply(.SD, \(x) if (is.character(x)) trimws(x) else x)]
dt[, group := factor(fifelse(status == "Passed",
                             paste("Passed -", first_project), status),
                     groups)]

panel_n <- dt[!is.na(group), .N, group]
dt <- unique(dt[!is.na(group)], by = "fips")
dt[, (names(cont)) := lapply(.SD, as.numeric), .SDcols = names(cont)]

fmt_p <- \(p) ifelse(p < .001, "< 0.001", sprintf("%.3f", p))
fmt <- \(x, v) {
  d <- if (v == "first_year") 0 else if (v == "jail_incar_pct_2000") 2 else 3
  if (v %in% c("pop_2000", "median_hh_income", "total_jail_pop_2000"))
    formatC(round(x), format = "d", big.mark = ",")
  else sprintf(paste0("%.", d, "f"), x)
}

# Continuous variables
x <- melt(dt, "group", names(cont), variable.name = "var", na.rm = TRUE)

ct <- x[, {
  q <- quantile(value, c(.5, .25, .75))
  .(cell = sprintf("%s [%s, %s]",
                   fmt(q[1], var[1]), fmt(q[2], var[1]), fmt(q[3], var[1])))
}, .(var, group)]

ct <- dcast(ct, var ~ group, value.var = "cell", fill = "--")
ct[x[, .(p = fmt_p(kruskal.test(value ~ group)$p.value)), var],
   p := i.p, on = "var"]
ct[, `:=`(variable = cont[var], level = "Median [IQR]", var = NULL)]

# Categorical variables
x <- melt(dt, "group", names(cats), variable.name = "var",
          value.name = "level", na.rm = TRUE)

cc <- x[, .N, .(var, level, group)
][, cell := sprintf("%s (%.1f%%)", N, 100 * N / sum(N)),
  .(var, group)]

cc <- dcast(cc, var + level ~ group, value.var = "cell",
            fill = "0 (0.0%)")

cc[x[, .(p = fmt_p(suppressWarnings(
  chisq.test(table(level, group))$p.value))), var],
  p := i.p, on = "var"]

cc[, `:=`(
  variable = fifelse(rowid(var) == 1, cats[var], ""),
  p = fifelse(rowid(var) == 1, p, ""),
  var = NULL
)]

# Counts + save
counts <- data.table(
  variable = c("Counties", "County-years observed"),
  level = "n",
  rbind(
    formatC(table(dt$group)[groups], big.mark = ","),
    formatC(setNames(panel_n$N, panel_n$group)[groups], big.mark = ",")
  ),
  p = ""
)

tab <- rbind(counts, ct, cc, fill = TRUE)
setcolorder(tab, c("variable", "level", groups, "p"))

fwrite(tab, out)