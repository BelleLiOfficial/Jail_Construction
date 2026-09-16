# Add jail rated capacity and jail population data from 2002-2022 to the jail construction data with covariates and expenditure
library(data.table)

jail_construction_cov_exp_2002_2022 <- fread(
  "1-Data-Management/1-Dataset/jail_construction_cov_exp_2002_2022.csv"
)

incarceration_trends <- fread(
  "1-Data-Management/1-Dataset/incarceration_trends_county.csv"
)

# Keep jail population and capacity, 2002–2022
jail_pop_capa_2002_2022 <- incarceration_trends[
  year %between% c(2002, 2022),
  .(year, county_fips, total_jail_pop, jail_rated_capacity)
]

# Make FIPS compatible
jail_pop_capa_2002_2022[
  , county_fips := sprintf("%05d", as.integer(county_fips))
]

jail_construction_cov_exp_2002_2022[
  , fips := sprintf("%05d", as.integer(fips))
]

# Merge
jail_construction_cov_exp_2002_2022 <- merge(
  jail_construction_cov_exp_2002_2022,
  jail_pop_capa_2002_2022,
  by.x = c("fips", "YEAR4"),
  by.y = c("county_fips", "year"),
  all.x = TRUE
)

fwrite(jail_construction_cov_exp_2002_2022, "1-Data-Management/1-Dataset/jail_construction_cov_exp_incartrend_2002_2022.csv")
