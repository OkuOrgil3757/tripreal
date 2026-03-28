# Checkpoint 2: EDA Report Rubric
## 15% of Final Grade

---

## Grading Criteria

| Criterion | Excellent (90-100%) | Good (80-89%) | Satisfactory (70-79%) | Needs Work (60-69%) | Incomplete (<60%) |
|-----------|---------------------|---------------|----------------------|---------------------|-------------------|
| **Data Acquisition (20%)** | Data fully collected; collection process documented; reproducible | Data collected with documentation | Data present but collection not documented | Partial data only | Data not collected |
| **Data Quality (20%)** | Thorough quality assessment; all issues identified and addressed | Good quality check; most issues addressed | Basic quality check | Limited quality review | No quality assessment |
| **Visualizations (25%)** | 5+ insightful visualizations; well-designed; clearly labeled | Good visualizations with clear insights | Basic visualizations present | Few or unclear visuals | Missing visualizations |
| **Insights (20%)** | Deep insights that inform modeling approach; hypotheses generated | Good insights with clear implications | Some insights identified | Surface-level observations | No meaningful insights |
| **Documentation (10%)** | Complete, clear documentation; easy to follow | Good documentation | Adequate documentation | Sparse documentation | Poor or no documentation |
| **Gallery Walk (5%)** | Engaged presentation; helpful peer feedback given | Good participation | Present and participated | Minimal engagement | Did not participate |

---

## Point Breakdown

| Criterion | Points |
|-----------|--------|
| Data Acquisition | 20 |
| Data Quality | 20 |
| Visualizations | 25 |
| Insights | 20 |
| Documentation | 10 |
| Gallery Walk Participation | 5 |
| **Total** | **100** |

---

## Visualization Requirements

Must include at least 5 visualizations from different categories:

### Distribution Visualizations (need at least 1)
- Histogram
- Box plot
- Density plot
- Violin plot

### Relationship Visualizations (need at least 1)
- Scatter plot
- Correlation heatmap
- Pair plot

### Categorical Visualizations (need at least 1)
- Bar chart
- Grouped bar chart
- Stacked bar chart

### Time/Trend Visualizations (if applicable)
- Line chart
- Area chart

### Additional (student choice)
- Any visualization that adds insight

---

## What "Excellent" Looks Like

### Data Acquisition
- Complete dataset loaded and accessible
- Collection script/process documented
- Data can be recreated from documentation
- Clear description of what each column means

### Data Quality
- Missing values quantified for every column
- Strategy for handling missing data documented
- Duplicates checked and handled
- Outliers identified with reasoning for handling
- Data types all appropriate

### Visualizations
- Each visualization has a clear purpose
- Axes labeled with units
- Titles describe what viewer should see
- Colors used meaningfully
- Appropriate chart type for the data

### Insights
Example excellent insights:
- "PM2.5 levels show strong weekly patterns, suggesting traffic-related sources. This will be important for the prediction model."
- "Income and spending have a correlation of 0.7, but several outliers suggest data quality issues in self-reported income."
- "The target variable is heavily imbalanced (90% negative), requiring stratified sampling or resampling techniques."

### Documentation
- Someone else could understand your data from the report
- Decisions are justified
- Process is reproducible

---

## Common Issues That Lower Grades

### Data Acquisition
- Data not actually collected (just proposed)
- Collection process unclear
- Missing metadata about columns

### Data Quality
- No discussion of missing values
- Outliers ignored
- Data types not checked

### Visualizations
- Default plots without customization
- Unlabeled axes
- Wrong chart type for data
- Visualizations that don't tell a story

### Insights
- Stating the obvious: "The data has 1000 rows"
- Not connecting to the project goals
- No hypotheses for modeling

### Documentation
- Notebook runs but isn't explained
- Missing context for decisions
- Hard to navigate

---

## Gallery Walk Expectations

### As a Presenter
- Laptop showing your EDA notebook/visualizations
- Ready to explain what you found
- Open to questions and feedback

### As a Reviewer
- Visit at least 4 other students' stations
- Leave written feedback for each: "One thing I learned / One suggestion"
- Ask thoughtful questions
- Be constructive and specific

---

## Feedback Template

### Strengths
-
-
-

### Areas for Improvement
-
-
-

### Grade: ___/100

### Data Ready for Modeling?
- [ ] Yes, ready to proceed
- [ ] Minor issues to address first
- [ ] Significant cleanup needed

---

*This rubric will be used during the Week 5 EDA Gallery Walk.*
