import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

FEATURES=["rainfall_mm","rainfall_3hr_mm","rainfall_24hr_mm","elevation_m","slope",
          "drainage_capacity","drainage_blockage","water_level_cm",
          "historical_flood_frequency","previous_waterlogging_reports"]

class FloodModel:
    def __init__(self):
        base=os.path.dirname(os.path.dirname(__file__))
        self.csv=os.path.join(base,"dataset","flood_dataset.csv")
        self.model_path=os.path.join(base,"ml","flood_model.joblib")
        os.makedirs(os.path.dirname(self.model_path),exist_ok=True)
        self.model=None
        self.load_or_train()

    def load_or_train(self):
        if os.path.exists(self.model_path):
            self.model=joblib.load(self.model_path)
            return
        df=pd.read_csv(self.csv).dropna()
        X=df[FEATURES]
        y=df["risk_category"]
        X_train,X_test,y_train,y_test=train_test_split(X,y,test_size=.25,random_state=42)
        self.model=RandomForestClassifier(n_estimators=100,random_state=42,max_depth=5)
        self.model.fit(X_train,y_train)
        joblib.dump(self.model,self.model_path)
        y_pred=self.model.predict(X_test)
        self.metrics={
            "accuracy":round(accuracy_score(y_test,y_pred),3),
            "precision":round(precision_score(y_test,y_pred,average="weighted",zero_division=0),3),
            "recall":round(recall_score(y_test,y_pred,average="weighted",zero_division=0),3),
            "f1":round(f1_score(y_test,y_pred,average="weighted",zero_division=0),3),
            "confusion_matrix":confusion_matrix(y_test,y_pred,labels=["Low","Moderate","High","Critical"]).tolist()
        }

    def predict(self, values):
        row=[[values[f] for f in FEATURES]]
        category=str(self.model.predict(row)[0])
        classes=list(self.model.classes_)
        probs=self.model.predict_proba(row)[0]
        model_probability=float(max(probs))*100
        # Use the category thresholds consistently; add weighted drivers for explainability.
        rainfall=float(values["rainfall_mm"])
        blockage=float(values["drainage_blockage"])
        water=float(values["water_level_cm"])
        elevation=float(values["elevation_m"])
        score=(rainfall*.38 + blockage*.32 + water*.24 + max(0,20-elevation)*.8 + model_probability*.2)
        score=max(0,min(100,score))
        category=self.category(score)
        factors=[
            {"factor":"Rainfall","value":round(rainfall,1),"impact":"high" if rainfall>=60 else "moderate"},
            {"factor":"Drainage blockage","value":round(blockage,1),"impact":"high" if blockage>=50 else "moderate"},
            {"factor":"Water level","value":round(water,1),"impact":"high" if water>=50 else "moderate"},
            {"factor":"Elevation","value":round(elevation,1),"impact":"high" if elevation<6 else "moderate"},
        ]
        factors.sort(key=lambda x:0 if x["impact"]=="high" else 1)
        return score,category,factors

    @staticmethod
    def category(score):
        if score>=75:return "Critical"
        if score>=50:return "High"
        if score>=25:return "Moderate"
        return "Low"
