#!/usr/bin/env Rscript
# Reproducible HEOR-style descriptive Medicare Part D spending analysis
# Dependencies: BASE R ONLY; run from repository root.
# Observations must be based on actual 2024 CMS release data, NEVER synthetic data.

options(stringsAsFactors=FALSE, timeout=180)
dir.create("data", showWarnings=FALSE)
dir.create("figures", showWarnings=FALSE)
dir.create("report", showWarnings=FALSE)

cms_url <- "https://data.cms.gov/sites/default/files/2026-06/98218f98-166c-4723-8438-c344a4ef96a6/DSD_PTD_RY26_P04_V10_DY24_BGM.csv"
local_csv <- file.path("data", "cms_partd_spending_by_drug_2024.csv")
if (!file.exists(local_csv)) {
  message("Downloading official CMS CSV...")
  ok <- tryCatch({
    download.file(cms_url, destfile=local_csv, mode="wb", quiet=FALSE, method="libcurl")
    TRUE
  }, error=function(e) {
    message("Automatic download failed: ", conditionMessage(e))
    FALSE
  })
  if (!ok || !file.exists(local_csv) || file.size(local_csv) < 1000) {
    if (file.exists(local_csv)) unlink(local_csv)
    stop(paste0("No valid CMS file. Download the official 2024 CSV from ",
                "https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-medicaid-spending-by-drug/medicare-part-d-spending-by-drug",
                " and save as ", local_csv))
  }
}
raw <- read.csv(local_csv, check.names=FALSE, colClasses="character", na.strings=c("", "NA", "N/A", "*"))
names(raw) <- trimws(names(raw))
required <- c("Brnd_Name", "Mftr_Name", paste0("Tot_Spndng_", 2020:2024), paste0("Tot_Clms_", 2020:2024))
missing_columns <- setdiff(required, names(raw))
if (length(missing_columns)) stop("Unrecognized CMS release; missing fields: ", paste(missing_columns,collapse=", "))

brands <- c("Ozempic", "Jardiance", "Trulicity")
parse_num <- function(z) suppressWarnings(as.numeric(gsub("[$,]", "", as.character(z))))
rows <- vector("list", length(brands))
for (i in seq_along(brands)) {
  b <- brands[i]
  candidates <- raw[tolower(trimws(raw$Brnd_Name)) == tolower(b), , drop=FALSE]
  if (!nrow(candidates)) stop("Brand not found in CMS data: ", b)
  mftr <- tolower(trimws(candidates$Mftr_Name))
  # 2024 CMS spending-by-drug file includes aggregated drug rows + manufacturer rows.
  # Prefer an identifiable overall aggregate; NEVER double count manufacturer rows.
  is_overall <- mftr %in% c("overall", "all manufacturers", "all", "overall manufacturers") | grepl("^overall\\b", mftr)
  if (sum(is_overall, na.rm=TRUE)==1) {
    chosen <- candidates[which(is_overall), , drop=FALSE]
  } else if (nrow(candidates)==1) {
    chosen <- candidates
  } else {
    stop(paste0("Ambiguous manufacturer rows for ",b," (",nrow(candidates),
         " rows; overall matches=",sum(is_overall, na.rm=TRUE),"). Inspect Mftr_Name and select an overall row without duplication."))
  }
  rows[[i]] <- chosen
  message("Selected: ", b, " | manufacturer row = ", chosen$Mftr_Name)
}
selected <- do.call(rbind, rows)

years <- 2020:2024
long <- do.call(rbind, lapply(seq_len(nrow(selected)), function(i) {
  s <- selected[i,]
  data.frame(drug=brands[i], year=years,
    spending=sapply(years, function(y) parse_num(s[[paste0("Tot_Spndng_",y)]])),
    claims=sapply(years, function(y) parse_num(s[[paste0("Tot_Clms_",y)]])))
}))
long$spending_per_fill <- ifelse(long$claims>0, long$spending / long$claims, NA_real_)
long$spending_billion <- long$spending / 1e9
long$claims_million <- long$claims / 1e6
if (any(!is.finite(long$spending) | !is.finite(long$claims) | long$claims<=0))
  stop("Missing, redacted, or invalid annual spending/claims found. Do not impute zero. Inspect data.")
write.csv(long, "data/analysis_results.csv", row.names=FALSE, na="")

# Additive endpoint decomposition (not causal). Reference 2020 then reverse reference.
decomp <- do.call(rbind, lapply(brands, function(b){
  d <- long[long$drug==b,,drop=FALSE]
  a <- d[d$year==2020,]; z <- d[d$year==2024,]
  q0<-a$claims; q1<-z$claims; p0<-a$spending_per_fill; p1<-z$spending_per_fill
  vol_2020 <- (q1-q0)*p0
  per_fill_2024 <- q1*(p1-p0)
  vol_2024 <- (q1-q0)*p1
  per_fill_2020 <- q0*(p1-p0)
  out <- data.frame(drug=b, spending_2020=a$spending, spending_2024=z$spending,
    delta_spending=z$spending-a$spending,
    volume_effect_base2020=vol_2020, per_fill_effect_base2024=per_fill_2024,
    volume_effect_base2024=vol_2024, per_fill_effect_base2020=per_fill_2020,
    volume_effect_symmetric=(vol_2020+vol_2024)/2,
    per_fill_effect_symmetric=(per_fill_2024+per_fill_2020)/2)
  stopifnot(abs((vol_2020+per_fill_2024)-out$delta_spending)<0.05,
            abs((out$volume_effect_symmetric+out$per_fill_effect_symmetric)-out$delta_spending)<0.05)
  out
}))
write.csv(decomp,"data/decomposition_results.csv",row.names=FALSE)

# Base R graphical outputs: no package dependency.
palette <- c("#2463A6","#1F8365","#BF7034")
render_lines <- function(col, ylab, filename, multiplier, fmt, heading) {
  png(filename,width=1550,height=950,res=170)
  par(mar=c(5.2,6.8,4.6,2),mgp=c(3.5,1,0))
  matrix_y <- sapply(brands, function(b) long[long$drug==b,col])
  ylim <- range(c(0,matrix_y),finite=TRUE)*c(1,1.13)
  plot(years, matrix_y[,1]/multiplier, type="o",lwd=3,pch=19,col=palette[1],
       ylim=ylim/multiplier,xlim=c(2020,2024),xaxt="n",xlab="Benefit year",ylab=ylab,
       main=heading,cex.main=1.15)
  axis(1,at=years)
  for(i in 2:length(brands)) lines(years,matrix_y[,i]/multiplier,type="o",lwd=3,pch=19,col=palette[i])
  grid(col="#D8DDE3")
  legend("topleft",legend=brands,col=palette,lwd=3,pch=19,bty="n",cex=.92)
  mtext("CMS Medicare Part D | Gross cost; not rebate-adjusted | Source: 2024 annual release",side=1,line=3.75,cex=.75,col="#555555")
  dev.off()
}
render_lines("spending","Gross drug spending (USD billions)","figures/spending_trends.png",1e9,NULL,
             "Medicare Part D: Selected Drug Spending (2020–2024)")
render_lines("claims","Prescription fills (millions)","figures/utilization_trends.png",1e6,NULL,
             "Medicare Part D: Selected Drug Fills (2020–2024)")

png("figures/spending_decomposition.png",width=1550,height=950,res=170)
par(mar=c(6,7,5.2,2),mgp=c(3,1,0))
vals <- t(as.matrix(decomp[,c("volume_effect_symmetric","per_fill_effect_symmetric")]))/1e9
colnames(vals)<-decomp$drug
barplot(vals, beside=FALSE,col=c("#2463A6","#BF7034"),border=NA,
        main="2020–2024 Change in Gross Spending: Additive Decomposition",
        ylab="Contribution to gross spending change (USD billions)",las=1,cex.names=1.05)
abline(h=0,lwd=1.2)
legend("topleft",legend=c("Prescription-fill volume","Average gross spending per fill"),
       fill=c("#2463A6","#BF7034"),bty="n",cex=.90)
mtext("Symmetric (average of 2020-base and 2024-base) accounting decomposition; not causal",side=1,line=4.2,cex=.72,col="#555555")
dev.off()

# One-page PDF report, based exclusively on real numbers computed above.
pdf("report/executive_summary_R.pdf", width=8.5,height=11,pointsize=10,onefile=TRUE)
par(mar=c(0,0,0,0));plot.new()
text(.07,.955,"MEDICARE PART D  |  HEOR RESEARCH BRIEF",adj=0,cex=.90,col="#2463A6",font=2)
text(.07,.914,"Selected drug spending and utilization, 2020–2024",adj=0,cex=1.24,font=2)
text(.07,.882,"Source: CMS 2024 release (2020–2024 benefit years)  •  Descriptive case study",adj=0,cex=.83,col="#444444")
segments(.07,.861,.93,.861,col="#B6C2D0",lwd=1.3)
text(.07,.831,"KEY RESULTS",adj=0,cex=.98,font=2)
ys <- c(.790,.748,.706)
for(i in seq_along(brands)) {
  d <- decomp[decomp$drug==brands[i],]
  message <- sprintf("%s   Gross spending: $%.2fB → $%.2fB  |  Δ $%+.2fB",
    brands[i],d$spending_2020/1e9,d$spending_2024/1e9,d$delta_spending/1e9)
  text(.07,ys[i],message,adj=0,cex=.89)
}
text(.07,.648,"DECOMPOSITION  |  2020 to 2024",adj=0,cex=.98,font=2)
ys <- c(.612,.574,.536)
for(i in seq_along(brands)) {
  d <- decomp[decomp$drug==brands[i],]
  t<-sprintf("%s: fills %+.2fB  |  spending/fill %+.2fB  |  total %+.2fB",
       brands[i],d$volume_effect_symmetric/1e9,d$per_fill_effect_symmetric/1e9,d$delta_spending/1e9)
  text(.07,ys[i],t,adj=0,cex=.80)
}
text(.07,.468,"METHOD",adj=0,cex=.98,font=2)
text(.07,.439,"S = fills × (gross spending / fills). Changes decomposed with a symmetric",adj=0,cex=.85)
text(.07,.413,"average of two reference-year accounting decompositions, not causal effects.",adj=0,cex=.85)
text(.07,.361,"INTERPRETATION & CAUTIONS",adj=0,cex=.98,font=2)
text(.07,.329,"Gross spending includes plan and patient payments; manufacturer rebates and",adj=0,cex=.85)
text(.07,.303,"price concessions are excluded. Spending/fill is not standardized dose price.",adj=0,cex=.85)
text(.07,.277,"Trends may reflect utilization, dosage mix, fill length, or other factors.",adj=0,cex=.85)
text(.07,.251,"The three brands are examples, not a therapeutic-class comparison.",adj=0,cex=.85)
text(.07,.191,"NEXT ANALYTIC STEP",adj=0,cex=.98,font=2)
text(.07,.160,"Evaluate broader therapeutic classes and standardized utilization, and obtain",adj=0,cex=.85)
text(.07,.134,"rebate-adjusted spending or outcomes data before payer-value conclusions.",adj=0,cex=.85)
segments(.07,.092,.93,.092,col="#B6C2D0")
text(.07,.068,"CMS Medicare Part D Spending by Drug | data.cms.gov | Analysis generated from source CSV",adj=0,cex=.72,col="#555555")
dev.off()
cat("DONE: wrote real-data charts, numeric CSV outputs, and report/executive_summary_R.pdf\n")
