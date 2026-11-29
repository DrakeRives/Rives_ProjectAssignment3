
# Rives_ProjectAssignment3.R

library(tidyverse)
set.seed(090)

# Load Data
acre <- read_csv("MISSISSIPPI_CROP_ACREAGE_CLEANED_20261113.csv", show_col_types = FALSE)
wq   <- read_csv("MS_WATERSTATIONS_DAILY_CLEANED.csv", show_col_types = FALSE)

# build Table
# Water -  yearly average nitrogen concentration
water <- wq %>%
  filter(PARAMSHORTNAME == "TOTAL NITROGEN") %>%
  mutate(year = as.numeric(format(as.Date(DATE), "%Y"))) %>%
  group_by(station = SHORTNAME, year) %>%
  summarise(nitrogen = mean(CONCDAY), flow = mean(Q), .groups = "drop")

# Crops - total harvested acres in the station counties each year
crops <- acre %>%
  filter(STUDY_AREA_GROUP == "STATION COUNTY",
         `DATA ITEM` != "COTTON, UPLAND, IRRIGATED - ACRES HARVESTED") %>%
  group_by(year = YEAR) %>%
  summarise(crop_acres = sum(VALUE), .groups = "drop")

df <- inner_join(water, crops, by = "year") %>%
  mutate(station = factor(station)) %>%
  drop_na()

write_csv(df, "LastName_ProjectAssignment3_clean.csv")
cat("Rows used:", nrow(df), "\n")

# train and test split
train_rows <- sample(nrow(df), size = round(0.8 * nrow(df)))
train <- df[train_rows, ]
test  <- df[-train_rows, ]

# process
for (col in c("crop_acres", "flow")) {
  m <- mean(train[[col]]); s <- sd(train[[col]])
  train[[col]] <- (train[[col]] - m) / s
  test[[col]]  <- (test[[col]]  - m) / s
}

make_x <- function(d) {
  x <- model.matrix(~ crop_acres + flow + station, data = d)[, -1]
  data.frame(x, nitrogen = d$nitrogen)
}
train_x <- make_x(train)
test_x  <- make_x(test)

# Model data
fit <- lm(nitrogen ~ ., data = train_x)
summary(fit)

# validate data results
score <- function(actual, predicted) {
  c(R2   = cor(actual, predicted)^2,
    RMSE = sqrt(mean((actual - predicted)^2)),
    MAE  = mean(abs(actual - predicted)))
}
results <- rbind(
  Train = score(train_x$nitrogen, predict(fit, train_x)),
  Test  = score(test_x$nitrogen,  predict(fit, test_x))
)
print(round(results, 3))

# plot data
png("output/Rives_ProjectAssignment3.png", width = 1200, height = 500, res = 120)
par(mfrow = c(1, 2), mar = c(5, 5, 4, 2))

# Left panel: observed vs predicted (test set)
obs   <- test_x$nitrogen
pred  <- predict(fit, test_x)
lims  <- range(c(obs, pred))
st    <- factor(sub("USGS-", "", test$station))
cols  <- rainbow(nlevels(st))

plot(obs, pred, xlim = lims, ylim = lims, asp = 1,
     pch = 19, cex = 1.5, col = cols[st],
     xlab = "Observed nitrogen (mg/L)", ylab = "Predicted nitrogen (mg/L)",
     main = "Test set: observed vs predicted", las = 1)
abline(0, 1, lty = 2, col = "gray40")
grid(col = "gray90")
legend("bottomright", legend = levels(st), col = cols, pch = 19,
       cex = 0.6, title = "Station", bg = "white")
legend("topleft", bty = "n", cex = 0.9,
       legend = c(paste0("Test R2 = ", round(results["Test", "R2"], 2)),
                  paste0("RMSE = ", round(results["Test", "RMSE"], 2), " mg/L")))

plot(fit, which = 1)
dev.off()
print(summary(fit))
car::vif(fit)