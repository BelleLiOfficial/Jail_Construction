# Event studies on expenditures by project type and prior defeated proposal

library(did)
library(data.table)
library(ggplot2)
library(here)

options(max.print = 100000)

dt <- fread(here("1-Data-Management", "1-Dataset",
                 "jail_construction_cov_exp_2002_2022.csv"))

# Convert urbanicity to factor and check NA
dt[, urbanicity := factor(urbanicity)]
sum(is.na(dt$urbanicity))

# Combine correction + police spending
dt[, correction_police_pc :=
     CORRECT_TOTAL_EXP_real_pc + POLICE_PROT_TOTAL_EXP_real_pc]

# Combine health + social welfare spending
health_vars <- c(
  "HEALTH_TOTAL_EXPEND_real_pc",
  "TOTAL_HOSPITAL_TOTAL_EXP_real_pc",
  "HOUS___COM_TOTAL_EXP_real_pc",
  "PUBLIC_WELF_TOTAL_EXP_real_pc",
  "PARKS___REC_TOTAL_EXP_real_pc"
)

dt[, health_social_pc :=
     fifelse(rowSums(!is.na(.SD)) == 0, NA_real_,
             rowSums(.SD, na.rm = TRUE)),
   .SDcols = health_vars]

# Outcomes
outcomes <- c(
  "correction_police_pc",
  "JUDICIAL_TOTAL_EXPEND_real_pc",
  "HEALTH_TOTAL_EXPEND_real_pc",
  "TOTAL_HOSPITAL_TOTAL_EXP_real_pc",
  "HOUS___COM_TOTAL_EXP_real_pc",
  "ELEM_EDUC_TOTAL_EXP_real_pc",
  "PARKS___REC_TOTAL_EXP_real_pc",
  "PUBLIC_WELF_TOTAL_EXP_real_pc",
  "health_social_pc",
  "TOTAL_REVENUE",
  "TOTAL_IG_REVENUE",
  "TOTAL_LTD_OUT",
  "TOTAL_LTD_ISSUED",
  "TOTAL_EXPENDITURE"
)


for (project in c("Jail Expansion", "New Jail")) {
  
  for (defeat in c(0, 1)) {
    
    d <- copy(dt[
      (is.na(first_year) | first_project == project) &
        defeat_before_pass == defeat
    ])
    
    d[, treat_year := fifelse(is.na(first_year), 0L, as.integer(first_year))]
    
    # Figure folder
    fig_dir <- here(
      "3-Figures",
      "DID",
      gsub(" ", "_", project),
      paste0("defeat_before_pass_", defeat)
    )
    
    dir.create(fig_dir, recursive = TRUE, showWarnings = FALSE)
    
    for (y in outcomes) {
      
      cat(
        "\n\n",
        project,
        " | defeat_before_pass = ", defeat,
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
      
      # Plot
      p <- ggdid(e) +
        labs(
          title = paste0(
            project,
            " | Defeat Before Pass = ", defeat,
            "\n", y
          ),
          x = "Years Relative to Plan Approval",
          y = "ATT on Real Per-Capita Expenditure"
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
}

# Trouble shoot the Xformul = urbanicity issue: sparse
dcast(
  dt[, .(N_counties = uniqueN(id)),
    by = .(first_year, urbanicity)],
  first_year ~ urbanicity,
  value.var = "N_counties",
  fill = 0
)