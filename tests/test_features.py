import pandas as pd
from src_pipeline import make_features
def test_lags_use_past_only():
 d=pd.DataFrame({'month':['2011-01','2011-02','2011-03','2011-04','2011-05'],'revenue':[100,120,130,140,160]})
 o=make_features(d); r=o[o.month==pd.Timestamp('2011-04-01')].iloc[0]
 assert r.lag_1==130 and r.lag_2==120 and round(r.rolling_3_mean,2)==116.67
def test_feature_names():
 d=pd.DataFrame({'month':['2011-01','2011-02','2011-03','2011-04'],'revenue':[1,2,3,4]}); o=make_features(d)
 assert {'lag_1','lag_2','lag_3','rolling_3_mean','rolling_3_std'}.issubset(o.columns)
