from __future__ import annotations

import math
from datetime import date,timedelta
from typing import Any
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error,mean_squared_error

def _features(returns: list[float]) -> list[float]:
    recent5,recent10=returns[-5:],returns[-10:]
    return [*recent5,float(np.mean(recent5)),float(np.std(recent5)),
        float(np.mean(recent10)),float(np.std(recent10)),
        float(np.prod([1+x for x in recent5])-1),float(np.prod([1+x for x in recent10])-1)]

def run_experiment(bars: list[dict[str,Any]],horizon: int=5) -> dict[str,Any]:
    horizon=max(1,min(int(horizon),20)); closes=[float(bar["close"]) for bar in bars]
    if len(closes)<45: raise ValueError("Se necesitan al menos 45 cierres diarios para ejecutar el experimento.")
    returns=[closes[i]/closes[i-1]-1 for i in range(1,len(closes))]
    X,y=[],[]
    for i in range(10,len(returns)):
        X.append(_features(returns[:i])); y.append(returns[i])
    X,y=np.asarray(X,dtype=float),np.asarray(y,dtype=float)
    split=max(20,int(len(X)*.8))
    if len(X)-split<5: raise ValueError("No hay suficientes observaciones para separar entrenamiento y validación.")
    model=RandomForestRegressor(n_estimators=160,max_depth=4,min_samples_leaf=4,
        max_features=.85,random_state=42,n_jobs=-1)
    model.fit(X[:split],y[:split])
    test_predictions=model.predict(X[split:]); actual=y[split:]; baseline=X[split:,0]
    mae=float(mean_absolute_error(actual,test_predictions))
    rmse=float(math.sqrt(mean_squared_error(actual,test_predictions)))
    baseline_mae=float(mean_absolute_error(actual,baseline))
    direction=float(np.mean(np.sign(test_predictions)==np.sign(actual))*100)
    model.fit(X,y); evolving_returns=list(returns); current_price=closes[-1]; forecast=[]
    error_scale=max(mae,.002); cursor=date.fromisoformat(bars[-1]["date"])
    for step in range(1,horizon+1):
        predicted_return=float(np.clip(model.predict(np.asarray([_features(evolving_returns)]))[0],-.15,.15))
        current_price*=1+predicted_return; evolving_returns.append(predicted_return)
        while True:
            cursor+=timedelta(days=1)
            if cursor.weekday()<5:break
        spread=error_scale*math.sqrt(step)
        forecast.append({"date":cursor.isoformat(),"price":round(current_price,4),
            "lower":round(current_price*math.exp(-1.96*spread),4),
            "upper":round(current_price*math.exp(1.96*spread),4)})
    return {"model":"Random Forest Regressor","horizon":horizon,"last_close":closes[-1],
        "validation":{"method":"Separación cronológica 80/20; evaluación de retornos diarios a un paso.",
            "observations":int(len(actual)),"mae_return_pct":round(mae*100,4),
            "rmse_return_pct":round(rmse*100,4),"directional_accuracy_pct":round(direction,2),
            "baseline_mae_return_pct":round(baseline_mae*100,4)},
        "forecast":forecast,
        "uncertainty_note":"La banda es ilustrativa y se deriva del error de validación; no es un intervalo de confianza calibrado.",
        "warning":"Experimento educativo con datos históricos. No es una recomendación ni una señal de compra o venta."}
