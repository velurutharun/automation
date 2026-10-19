
import pandas as pd
import os
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

file = r"C:\Users\Rohith\Downloads\Untitled spreadsheet.xlsx"

df = pd.read_excel(file)
analyzer = SentimentIntensityAnalyzer()

def categorize(text):
    if pd.isna(text):
        return "Uncategorized"

    score = analyzer.polarity_scores(str(text))["compound"]

    if score >= 0.05:
        return "Positive"
    elif score <= -0.05:
        return "Negative"
    else:
        return "Neutral"

df["Categorized"] = df["Course Feedback"].apply(categorize)

df.to_excel(file, index=False)

os.startfile(file)
