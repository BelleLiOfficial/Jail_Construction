# ---------------------------------------------------------------------------
# For each county, identify whether a jail expansion or a new jail came
# first, counting only projects that passed (defeats and pendings excluded).
# ---------------------------------------------------------------------------

library(readr)
library(data.table)
library(DataEditR)
jail_expansion_raw <- as.data.table(read_csv("data-w7Itd.csv"))

# copy() is required: data.table's := modifies in place, so without it every
# column added below would also appear on jail_expansion_raw.
d <- copy(jail_expansion_raw)

# Row index to join the per-county result back on later.
d[, id := .I]

# Reshape: one row per project 
# Counties with multiple projects have them concatenated in a single tooltip,
# so the row-level `status` column can't distinguish which project was
# defeated. Splitting on "<br>" puts each project on its own row.
long <- d[, .(seg = unlist(strsplit(tooltip, "<br>", fixed = TRUE))), by = id]

# Restrict to passed 
long <- long[!grepl("Defeated", seg, fixed = TRUE) & !grepl("Pending", seg, fixed = TRUE)]

# Classify project type
# Only two types remain after the defeat filter, so the else branch is safe.
long[, type := ifelse(grepl("New Jail", seg, fixed = TRUE),
                      "New Jail", "Jail Expansion")]

# Extract the last year appeared in the seg
long[, year := as.integer(sub(".*\\((\\d{4})\\).*", "\\1", seg))]

# Earliest project per county 
first <- long[!is.na(year),
              .(first_project = type[which.min(year)],
                first_year    = min(year)),
              by = id]

# Right join keeps every county, including those with no datable project
# (first_project = NA).
d <- first[d, on = "id"]

fwrite(d, "jail_expansion_new_jail_clean.csv")

# ---------------------------------------------------------------------------
# Panel view graphs, 2002-2022, for new jails and jail expansions.
# Controls restricted to counties whose projects were pending or defeated.
# ---------------------------------------------------------------------------
library(panelView)

# Pending/defeated counties have first_project = NA (those segments were
# filtered out of `long`), so they carry no treatment year and stay untreated.
control_ids <- d[status %in% c("Pending", "Defeated"), id]

make_panel <- function(project) {
  ty <- d[, .(id, state, ty = ifelse(first_project == project, first_year, NA_integer_))]
  p  <- ty[CJ(id = d$id, year = 2002:2022), on = "id"]
  p[, `:=`(treat = as.integer(!is.na(ty) & year >= ty), y = 0)]
  p[!is.na(ty) | id %in% control_ids]          # treated + restricted controls
}

pv <- function(p, labs, ttl)
  panelview(y ~ treat, data = as.data.frame(p),
            index = c("id", "year"), type = "treat",
            by.timing = TRUE, collapse.history = FALSE, display.all = TRUE,
            axis.lab = "time", xlab = "Year", ylab = "County",
            legend.labs = labs, main = ttl)

# --- New jails -------------------------------------------------------------
p_nj <- make_panel("New Jail")
pv(p_nj, c("No new jail", "Build new jails"), "New Jails")

uniqueN(p_nj$id)                       # 942
p_nj[year == 2022, .N, by = treat]     # 655 treated, 287 control

# --- Jail expansions -------------------------------------------------------
p_je <- make_panel("Jail Expansion")
pv(p_je, c("No jail expansion", "Have jail expansions"), "Jail Expansions")

uniqueN(p_je$id)                       # 851
p_je[year == 2022, .N, by = treat]     # 564 treated, 287 control



