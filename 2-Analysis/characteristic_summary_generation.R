# County characteristics by jail-construction outcome
# Groups: Defeated | Pending | Passed - Jail Expansion | Passed - New Jail

library(data.table)
library(here)

infile <- here(
  "1-Data-Management",
  "1-Dataset",
  "jail_construction_cov_exp_2002_2022.csv"
)

outfile <- here(
  "4-Tables",
  "jail_group_summary_complete.csv"
)

cont <- c(pop_2000            = "Population, 2000",
          median_hh_income    = "Median household income ($)",
          poverty_rate        = "Poverty rate",
          unemployment_rate   = "Unemployment rate",
          black_rate          = "Black residents (proportion)",
          hispanic_rate       = "Hispanic residents (proportion)",
          poc_rate            = "Residents of color (proportion)",
          total_jail_pop_2000 = "Jail population, 2000",
          jail_incar_pct_2000 = "Jail incarceration percentage, 2000 (%)",
          first_year          = "Year of first project")

cats <- c(urbanicity = "Urbanicity (NCHS 2006)", region = "Census region")

grp_lv <- c("Defeated", "Pending", "Passed - Jail Expansion", "Passed - New Jail")
lvls   <- c("Large Central Metro", "Large Fringe Metro", "Medium Metro",
            "Small Metro", "Micropolitan", "Noncore",          # urbanicity
            "Midwest", "Northeast", "South", "West")           # region

# Counts printed with thousands separators; everything else to dp decimals.
comma <- c("pop_2000", "median_hh_income", "total_jail_pop_2000")
dp    <- c(jail_incar_pct_2000 = 2, first_year = 0)

fmt_p <- function(p) if (p < 0.001) "< 0.001" else sprintf("%.3f", p)

fmt_n <- function(x, v) {
  # format = "d" truncates, so round first.
  if (v %in% comma) return(formatC(round(x), format = "d", big.mark = ","))
  sprintf(paste0("%.", if (v %in% names(dp)) dp[[v]] else 3, "f"), x)
}

iqr <- function(x, v) {
  s <- fmt_n(quantile(x, c(.5, .25, .75)), v)
  sprintf("%s [%s, %s]", s[1], s[2], s[3])
}

## -------------------------------------------------------------------- data --
dt <- fread(infile, colClasses = list(character = "fips"))
# Source file has stray trailing whitespace (e.g. "Large Central Metro ").
dt[, names(dt) := lapply(.SD, function(x) if (is.character(x)) trimws(x) else x)]
dt[, group := factor(fifelse(status == "Passed",
                             paste("Passed -", first_project), status), grp_lv)]

# Counties outside the four groups (Passed with a blank first_project) would
# otherwise drop out silently.
if (dt[, anyNA(group)])
  warning(dt[is.na(group), sprintf("%d not assigned to a group: %s", .N,
                                   paste(county, state, sep = ", ", collapse = "; "))], call. = FALSE)

dt <- dt[!is.na(group)]

## --------------------------------------------------- collapse to counties --
# infile is a county-year panel, so a county with 21 years of finance data would
# otherwise count 21 times. Every variable summarised below is county-constant,
# so take one row per fips -- after checking that claim.
county_vars <- c("county", "state", "status", "first_project",
                 names(cont), names(cats))
varying <- dt[, lapply(.SD, uniqueN, na.rm = TRUE), by = fips, .SDcols = county_vars
][, lapply(.SD, max), .SDcols = county_vars]
bad <- names(varying)[unlist(varying) > 1L]
if (length(bad))
  stop("varies within fips: ", paste(bad, collapse = ", "), call. = FALSE)

# Observed county-years per group, for the table footer.
panel_n <- dt[, .N, by = group]

setorder(dt, fips, YEAR4)
dt <- unique(dt, by = "fips")
stopifnot(nrow(dt) == uniqueN(dt$fips))

dt[, (names(cont)) := lapply(.SD, as.numeric), .SDcols = names(cont)]

## ------------------------------------------------------- continuous rows --
long <- melt(dt, "group", names(cont), variable.name = "var")[!is.na(value)]

ct <- dcast(long[, .(cell = iqr(value, as.character(.BY$var))), by = .(var, group)],
            var ~ group, value.var = "cell", drop = c(TRUE, FALSE), fill = "--")
ct[long[, .(p = fmt_p(kruskal.test(value, droplevels(group))$p.value)), by = var],
   p := i.p, on = "var"]
ct[, `:=`(variable = cont[as.character(var)], level = "Median [IQR]", var = NULL)]

## ------------------------------------------------------ categorical rows --
mcat <- melt(dt, "group", names(cats), variable.name = "var", value.name = "level")
mcat[, level := factor(level, lvls)]

cc <- dcast(mcat[, .N, by = .(var, level, group)
][, cell := sprintf("%s (%.1f%%)", formatC(N, big.mark = ","),
                    100 * N / sum(N)), by = .(var, group)],
var + level ~ group, value.var = "cell", drop = c(TRUE, FALSE),
fill = "0 (0.0%)")
# Some expected cells are < 5, hence the suppressed approximation warning.
cc[mcat[, .(p = fmt_p(suppressWarnings(chisq.test(table(droplevels(level), group)))$p.value)),
        by = var], p := i.p, on = "var"]
cc[, `:=`(variable = fifelse(rowid(var) == 1L, cats[as.character(var)], ""),
          p = fifelse(rowid(var) == 1L, p, ""), var = NULL)]

## ------------------------------------------------------------------ write --
n <- data.table(variable = "Counties", level = "n",
                t(formatC(table(dt$group), big.mark = ",")), p = "")

py <- data.table(variable = "County-years observed", level = "n",
                 t(formatC(setNames(panel_n$N, panel_n$group)[grp_lv],
                           big.mark = ",")), p = "")

tab <- setcolorder(rbind(n, py, ct, cc), c("variable", "level", grp_lv, "p"))
fwrite(tab, outfile)