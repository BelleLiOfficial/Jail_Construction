# Plot the negative control candidates: water utilities, sewerage, financial administration, 
# central staff services. Evaluate the consistency of total expenditure after inflation 
# adjustment and per capita
library(data.table)
library(ggplot2)
complete_dt <- fread(here("1-Data-Management", "1-Dataset","jail_construction_cov_exp_2002_2022.csv"))
neg_control <- c("WATER_UTIL_TOTAL_EXP_real_pc",
                 "SEWERAGE_TOTAL_EXPEND_real_pc",
                 "FIN_ADMIN_TOTAL_EXP_real_pc",
                 "CEN_STAFF_TOTAL_EXPEND_real_pc")

# check the percentage of zero for all candidates
for (exp in neg_control) {
  print(complete_dt[get(exp) == 0, .N]/13666*100)
}

# More than half of the county-year have utilities' expenditure as zero
# Plot histograms for financial administration and central staff services

# Randomly select 20 counties
set.seed(23)

selected_counties <- sample(
  unique(complete_dt$fips),
  20
)

# Keep only those counties
plot_dt <- complete_dt[fips %in% selected_counties]

# Plot - Financial Administration Expenditure per capita
ggplot(
  plot_dt,
  aes(x = YEAR4, y = FIN_ADMIN_TOTAL_EXP_real_pc)
) +
  geom_line() +
  geom_point() +
  facet_wrap(~ fips, ncol = 4) +
  labs(
    x = "Year",
    y = "Financial Administration Expenditure per capita"
  ) +
  theme_minimal()

# Plot - Central Staff Services Expenditure per capita
ggplot(
  plot_dt,
  aes(x = YEAR4, y = CEN_STAFF_TOTAL_EXPEND_real_pc)
) +
  geom_line() +
  geom_point() +
  facet_wrap(~ fips, ncol = 4) +
  labs(
    x = "Year",
    y = "Central Staff Services Expenditure per capita"
  ) +
  theme_minimal()

# Plot - Total Financial Administration Expenditure - adjusted (1k)
ggplot(
  plot_dt,
  aes(x = YEAR4, y = FIN_ADMIN_TOTAL_EXP_real)
) +
  geom_line() +
  geom_point() +
  facet_wrap(~ fips, ncol = 4) +
  labs(
    x = "Year",
    y = "Total Financial Administration Expenditure - adjusted (1k)"
  ) +
  theme_minimal()

# Plot - Total Central Staff Services Expenditure - adjusted (1k) 
ggplot(
  plot_dt,
  aes(x = YEAR4, y = CEN_STAFF_TOTAL_EXPEND_real)
) +
  geom_line() +
  geom_point() +
  facet_wrap(~ fips, ncol = 4) +
  labs(
    x = "Year",
    y = "Total Central Staff Services Expenditure - adjusted (1k)"
  ) +
  theme_minimal()

