# Staggered DiD: jail expansion vs. new jail construction
# Outcomes: real per-capita expenditure + expenditure share

library(did)
library(readr)
library(data.table)
library(ggplot2)

dt <- setDT(read_csv("jail_construction_cov_exp_2001_2022.csv"))

# Outcomes
outcomes <- c(
  # Per capita
  "CORRECT_TOTAL_EXP_real_pc",
  "POLICE_PROT_TOTAL_EXP_real_pc",
  "JUDICIAL_TOTAL_EXPEND_real_pc",
  "HEALTH_TOTAL_EXPEND_real_pc",
  "TOTAL_HOSPITAL_TOTAL_EXP_real_pc",
  "HOUS___COM_TOTAL_EXP_real_pc",
  "ELEM_EDUC_TOTAL_EXP_real_pc",
  "PARKS___REC_TOTAL_EXP_real_pc",
  "PUBLIC_WELF_TOTAL_EXP_real_pc",
  "WELF_VEND_PMTS_MEDICAL_real_pc",
  
  # Share
  "CORRECT_TOTAL_EXP_real_share",
  "POLICE_PROT_TOTAL_EXP_real_share",
  "JUDICIAL_TOTAL_EXPEND_real_share",
  "HEALTH_TOTAL_EXPEND_real_share",
  "TOTAL_HOSPITAL_TOTAL_EXP_real_share",
  "HOUS___COM_TOTAL_EXP_real_share",
  "ELEM_EDUC_TOTAL_EXP_real_share",
  "PARKS___REC_TOTAL_EXP_real_share",
  "PUBLIC_WELF_TOTAL_EXP_real_share",
  "WELF_VEND_PMTS_MEDICAL_real_share"
)

# ------------------------------------------------------------
# Function to run DiD separately by project type
# ------------------------------------------------------------

run_project_did <- function(project_type) {
  
  # Keep counties with this project type + never-treated counties
  d <- copy(dt[
    is.na(first_year) | first_project == project_type
  ])
  
  # Treatment year: 0 = never treated
  d[, treat_year := fifelse(
    is.na(first_year),
    0L,
    as.integer(first_year)
  )]
  
  # Group-time ATT
  models <- setNames(lapply(outcomes, function(y) {
    
    att_gt(
      yname = y,
      tname = "YEAR4",
      idname = "id",
      gname = "treat_year",
      data = d,
      control_group = "notyettreated",
      est_method = "dr",
      allow_unbalanced_panel = TRUE,
      clustervars = "id",
      bstrap = TRUE,
      cband = TRUE
    )
    
  }), outcomes)
  
  # Overall ATT
  overall <- rbindlist(lapply(names(models), function(y) {
    
    x <- aggte(
      models[[y]],
      type = "simple",
      na.rm = TRUE
    )
    
    data.table(
      project = project_type,
      outcome = y,
      measure = fifelse(grepl("_pc$", y), "per capita", "share"),
      ATT = x$overall.att,
      SE = x$overall.se,
      CI_low = x$overall.att - 1.96 * x$overall.se,
      CI_high = x$overall.att + 1.96 * x$overall.se
    )
  }))
  
  # Event studies
  event <- lapply(
    models,
    \(x) aggte(
      x,
      type = "dynamic",
      min_e = -10,
      max_e = 10,
      na.rm = TRUE
    )
  )
  
  list(
    models = models,
    overall = overall,
    event = event
  )
}

# ------------------------------------------------------------
# Run separately
# ------------------------------------------------------------

expansion <- run_project_did("Jail Expansion")
new_jail  <- run_project_did("New Jail")

# ------------------------------------------------------------
# Overall results
# ------------------------------------------------------------

overall <- rbindlist(list(
  expansion$overall,
  new_jail$overall
))

print(overall)


# ============================================================
# Aggregate health/social welfare expenditure analysis
# ============================================================

health_pc_vars <- c(
  "HEALTH_TOTAL_EXPEND_real_pc",
  "TOTAL_HOSPITAL_TOTAL_EXP_real_pc",
  "HOUS___COM_TOTAL_EXP_real_pc",
  "PUBLIC_WELF_TOTAL_EXP_real_pc",
  "PARKS___REC_TOTAL_EXP_real_pc",
  "WELF_VEND_PMTS_MEDICAL_real_pc"
)

health_share_vars <- c(
  "HEALTH_TOTAL_EXPEND_real_share",
  "TOTAL_HOSPITAL_TOTAL_EXP_real_share",
  "HOUS___COM_TOTAL_EXP_real_share",
  "PUBLIC_WELF_TOTAL_EXP_real_share",
  "PARKS___REC_TOTAL_EXP_real_share",
  "WELF_VEND_PMTS_MEDICAL_real_share"
)

# Aggregate per-capita spending
dt[, health_social_pc := {
  x <- .SD
  out <- rowSums(x, na.rm = TRUE)
  out[rowSums(!is.na(x)) == 0] <- NA_real_
  out
}, .SDcols = health_pc_vars]

# Aggregate spending share
dt[, health_social_share := {
  x <- .SD
  out <- rowSums(x, na.rm = TRUE)
  out[rowSums(!is.na(x)) == 0] <- NA_real_
  out
}, .SDcols = health_share_vars]

aggregate_outcomes <- c(
  "health_social_pc",
  "health_social_share"
)

# ------------------------------------------------------------
# Aggregate DiD function
# ------------------------------------------------------------

run_aggregate_did <- function(project_type) {
  
  d <- copy(dt[
    is.na(first_year) | first_project == project_type
  ])
  
  d[, treat_year := fifelse(
    is.na(first_year),
    0L,
    as.integer(first_year)
  )]
  
  models <- setNames(lapply(aggregate_outcomes, function(y) {
    
    att_gt(
      yname = y,
      tname = "YEAR4",
      idname = "id",
      gname = "treat_year",
      data = d,
      control_group = "notyettreated",
      est_method = "dr",
      allow_unbalanced_panel = TRUE,
      clustervars = "id",
      bstrap = TRUE,
      cband = TRUE
    )
    
  }), aggregate_outcomes)
  
  overall <- rbindlist(lapply(names(models), function(y) {
    
    x <- aggte(
      models[[y]],
      type = "simple",
      na.rm = TRUE
    )
    
    data.table(
      project = project_type,
      outcome = y,
      measure = fifelse(
        y == "health_social_pc",
        "per capita",
        "share"
      ),
      ATT = x$overall.att,
      SE = x$overall.se,
      CI_low = x$overall.att - 1.96 * x$overall.se,
      CI_high = x$overall.att + 1.96 * x$overall.se
    )
  }))
  
  event <- lapply(
    models,
    \(x) aggte(
      x,
      type = "dynamic",
      min_e = -10,
      max_e = 10,
      na.rm = TRUE
    )
  )
  
  list(
    models = models,
    overall = overall,
    event = event
  )
}

# ------------------------------------------------------------
# Run aggregate models
# ------------------------------------------------------------

expansion_health <- run_aggregate_did("Jail Expansion")
newjail_health  <- run_aggregate_did("New Jail")

overall_health <- rbindlist(list(
  expansion_health$overall,
  newjail_health$overall
))

print(overall_health)

# ------------------------------------------------------------
# Save all event-study plots
# ------------------------------------------------------------

save_plot <- function(plot, filename) {
  ggsave(
    filename = file.path("did_plots", filename),
    plot = plot,
    width = 10,
    height = 6,
    dpi = 300
  )
}

# ------------------------------------------------------------
# Correction spending
# ------------------------------------------------------------

p1 <- ggdid(expansion$event$CORRECT_TOTAL_EXP_real_pc) +
  labs(
    title = "Jail Expansion and Correction Spending per Capita",
    x = "Years Relative to Plan Approval",
    y = "ATT on Real Per-Capita Expenditure"
  )

p2 <- ggdid(new_jail$event$CORRECT_TOTAL_EXP_real_pc) +
  labs(
    title = "New Jail Construction and Correction Spending per Capita",
    x = "Years Relative to Plan Approval",
    y = "ATT on Real Per-Capita Expenditure"
  )

p3 <- ggdid(expansion$event$CORRECT_TOTAL_EXP_real_share) +
  labs(
    title = "Jail Expansion and Correction Spending Share",
    x = "Years Relative to Plan Approval",
    y = "ATT on Expenditure Share"
  )

p4 <- ggdid(new_jail$event$CORRECT_TOTAL_EXP_real_share) +
  labs(
    title = "New Jail Construction and Correction Spending Share",
    x = "Years Relative to Plan Approval",
    y = "ATT on Expenditure Share"
  )

# ------------------------------------------------------------
# Public health spending
# ------------------------------------------------------------

p5 <- ggdid(expansion$event$HEALTH_TOTAL_EXPEND_real_pc) +
  labs(
    title = "Jail Expansion and Public Health Spending per Capita",
    x = "Years Relative to Plan Approval",
    y = "ATT on Real Per-Capita Expenditure"
  )

p6 <- ggdid(new_jail$event$HEALTH_TOTAL_EXPEND_real_pc) +
  labs(
    title = "New Jail Construction and Public Health Spending per Capita",
    x = "Years Relative to Plan Approval",
    y = "ATT on Real Per-Capita Expenditure"
  )

p7 <- ggdid(expansion$event$HEALTH_TOTAL_EXPEND_real_share) +
  labs(
    title = "Jail Expansion and Public Health Spending Share",
    x = "Years Relative to Plan Approval",
    y = "ATT on Expenditure Share"
  )

p8 <- ggdid(new_jail$event$HEALTH_TOTAL_EXPEND_real_share) +
  labs(
    title = "New Jail Construction and Public Health Spending Share",
    x = "Years Relative to Plan Approval",
    y = "ATT on Expenditure Share"
  )

# ------------------------------------------------------------
# Combined health/social welfare spending
# ------------------------------------------------------------

p9 <- ggdid(expansion_health$event$health_social_pc) +
  labs(
    title = "Jail Expansion and Combined Health and Social Welfare Spending per Capita",
    x = "Years Relative to Plan Approval",
    y = "ATT on Real Per-Capita Expenditure"
  )

p10 <- ggdid(expansion_health$event$health_social_share) +
  labs(
    title = "Jail Expansion and Combined Health and Social Welfare Spending Share",
    x = "Years Relative to Plan Approval",
    y = "ATT on Expenditure Share"
  )

p11 <- ggdid(newjail_health$event$health_social_pc) +
  labs(
    title = "New Jail Construction and Combined Health and Social Welfare Spending per Capita",
    x = "Years Relative to Plan Approval",
    y = "ATT on Real Per-Capita Expenditure"
  )

p12 <- ggdid(newjail_health$event$health_social_share) +
  labs(
    title = "New Jail Construction and Combined Health and Social Welfare Spending Share",
    x = "Years Relative to Plan Approval",
    y = "ATT on Expenditure Share"
  )

# ------------------------------------------------------------
# Save plots as PNG
# ------------------------------------------------------------

save_plot(p1,  "expansion_correction_pc.png")
save_plot(p2,  "new_jail_correction_pc.png")
save_plot(p3,  "expansion_correction_share.png")
save_plot(p4,  "new_jail_correction_share.png")

save_plot(p5,  "expansion_health_pc.png")
save_plot(p6,  "new_jail_health_pc.png")
save_plot(p7,  "expansion_health_share.png")
save_plot(p8,  "new_jail_health_share.png")

save_plot(p9,  "expansion_health_social_pc.png")
save_plot(p10, "expansion_health_social_share.png")
save_plot(p11, "new_jail_health_social_pc.png")
save_plot(p12, "new_jail_health_social_share.png")
