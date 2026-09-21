# A staggered difference-in-differences design was used to estimate changes in county 
# correction + policing expenditures,  public health expenditures, and CRI following 
# the year a jail construction plan was approved, using not-yet-treated counties as 
# the comparison group.

library(did)
library(data.table)
library(ggplot2)
library(here)

options(max.print = 100000)

dt <- fread(here("1-Data-Management", "1-Dataset",
                 "jail_construction_cov_exp_2002_2022.csv"))

# Combine correction + police spending
dt[, correction_police_pc :=
     CORRECT_TOTAL_EXP_real_pc + POLICE_PROT_TOTAL_EXP_real_pc]

# Combine health + social service spending
health_social_vars <- c(
  "HEALTH_TOTAL_EXPEND_real_pc",
  "TOTAL_HOSPITAL_TOTAL_EXP_real_pc",
  "HOUS___COM_TOTAL_EXP_real_pc",
  "PUBLIC_WELF_TOTAL_EXP_real_pc",
  "PARKS___REC_TOTAL_EXP_real_pc"
)

dt[, health_social_pc :=
     fifelse(rowSums(!is.na(.SD)) == 0, NA_real_,
             rowSums(.SD, na.rm = TRUE)),
   .SDcols = health_social_vars]

# Calculate the CRI

dt[, cri := (HEALTH_TOTAL_EXPEND_real +
             TOTAL_HOSPITAL_TOTAL_EXP_real +
             HOUS___COM_TOTAL_EXP_real +
             PUBLIC_WELF_TOTAL_EXP_real +
             PARKS___REC_TOTAL_EXP_real -
             CORRECT_TOTAL_EXP_real - 
             POLICE_PROT_TOTAL_EXP_real)/TOTAL_EXPENDITURE]

# Outcomes
outcomes <- c(
  "correction_police_pc",
  "HEALTH_TOTAL_EXPEND_real_pc",
  "cri"
)


for (project in c("Jail Expansion", "New Jail")) {
    
    d <- copy(dt[
      (is.na(first_year) | first_project == project)
    ])
    
    d[, treat_year := fifelse(is.na(first_year), 0L, as.integer(first_year))]
    
    # Figure folder
    fig_dir <- here(
      "3-Figures",
      "DID",
      gsub(" ", "_", project)
    )
    
    dir.create(fig_dir, recursive = TRUE, showWarnings = FALSE)
    
    for (y in outcomes) {
      
      cat(
        "\n\n",
        project,
        " | ", y,
        "\n",
        sep = ""
      )
      
      # Group-time ATT
      m <- att_gt(
        yname = y,
        tname = "YEAR4",
        idname = "id",
        gname = "treat_year",
        #xformla = ~ urbanicity,
        data = d,
        control_group = "notyettreated",
        anticipation = 1,
        est_method = "dr",
        allow_unbalanced_panel = TRUE,
        clustervars = "id",
        bstrap = TRUE,
        cband = TRUE
      )
      
      capture.output(summary(m), file = file.path(fig_dir, paste0(y, "_group_time_ATT.txt")))
      
      # Event study: -5 to +5
      e <- aggte(
        m,
        type = "dynamic",
        min_e = -5,
        max_e = 5,
        na.rm = TRUE
      )
      
      capture.output(summary(e), file = file.path(fig_dir, paste0(y, "_event_study.txt")))
      
      # Single aggregated ATT over first 5 treatment periods
      att5 <- aggte(
        m,
        type = "dynamic",
        min_e = 0,
        max_e = 4,
        na.rm = TRUE
      )
      
      capture.output(
        summary(att5),
        file = file.path(fig_dir, paste0(y, "_5yr_aggregated_ATT.txt"))
      )
      
      # Plot
      y_lab <- if (y == "cri") "ATT on CRI" else "ATT on Real Per-Capita Expenditure"
      
      p <- ggdid(e) +
        labs(
          title = paste0(
            project,
            "\n", y
          ),
          x = "Years Relative to Plan Approval",
          y = y_lab
        ) +
        scale_x_continuous(
          breaks = -5:5,
          limits = c(-5, 5)
        )
      
      print(p)
      
      ggsave(
        file.path(fig_dir, paste0(y, ".png")),
        p,
        width = 10,
        height = 6,
        dpi = 300
      )
    }
  }