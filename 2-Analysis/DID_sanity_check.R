# Event studies on jail population and jail capacity by project type

library(did)
library(data.table)
library(ggplot2)
library(here)

dt <- fread(here(
  "1-Data-Management", "1-Dataset",
  "jail_construction_cov_exp_incartrend_2002_2022.csv"
))

dt[, jail_incarceration_pct := total_jail_pop/POPULATION*100]

outcomes <- c("total_jail_pop", "jail_rated_capacity","jail_incarceration_pct")

for (project in c("Jail Expansion", "New Jail")) {
  
  # Keep this project type + never-treated counties
  d <- copy(dt[first_project == project | is.na(first_project)])
  
  d[, treat_year := fifelse(is.na(first_year), 0L, as.integer(first_year))]
  
  fig_dir <- here("3-Figures", "jail_population_capacity_incarrate_DID", project)
  dir.create(fig_dir, recursive = TRUE, showWarnings = FALSE)
  
  for (y in outcomes) {
    
    cat("\n\n", project, " | ", y, "\n", sep = "")
    
    # Group-time ATT
    m <- att_gt(
      yname = y,
      tname = "YEAR4",
      idname = "id",
      gname = "treat_year",
      data = d,
      control_group = "notyettreated",
      anticipation = 0,
      est_method = "dr",
      allow_unbalanced_panel = TRUE,
      clustervars = "id",
      bstrap = TRUE,
      cband = TRUE
    )
    
    capture.output(
      summary(m),
      file = file.path(fig_dir, paste0(y, "_group_time_ATT.txt"))
    )
    
    # Event study: -5 to +5
    e <- aggte(
      m,
      type = "dynamic",
      min_e = -5,
      max_e = 5,
      na.rm = TRUE
    )
    
    capture.output(
      summary(e),
      file = file.path(fig_dir, paste0(y, "_event_study.txt"))
    )
    
    # Plot
    p <- ggdid(e) +
      labs(
        title = paste0(project, "\n", y),
        x = "Years Relative to Plan Approval",
        y = "ATT"
      ) +
      scale_x_continuous(
        breaks = -5:5,
        limits = c(-5, 5)
      )
    
    print(p)
    
    ggsave(
      file.path(fig_dir, paste0(y, "_event_study.png")),
      p,
      width = 8,
      height = 6
    )
  }
}