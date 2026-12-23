from .models import FEATURES

LIMITS = {
    "engine_temperature": (70, 110),
    "oil_pressure": (20, 70),
    "rpm": (500, 6500),
    "vibration": (0, 3.0),
    "coolant_temperature": (65, 105),
    "battery_voltage": (12.0, 14.8),
}

class SensorMonitoringAgent:
    name = "Sensor Monitoring Agent"
    def run(self, v):
        alerts = []
        for key, (low, high) in LIMITS.items():
            if not low <= v[key] <= high:
                alerts.append(f"{key.replace('_',' ').title()} is outside the demo operating range.")
        return {"status": "Warning" if alerts else "Normal", "alerts": alerts}

class AnomalyDetectionAgent:
    name = "Anomaly Detection Agent"
    def run(self, anomaly):
        return {"status": "Anomaly detected" if anomaly else "No anomaly detected",
                "anomaly": bool(anomaly)}

class FaultDiagnosisAgent:
    name = "Fault Diagnosis Agent"
    def run(self, fault, confidence):
        return {"fault": fault, "model_score": round(confidence * 100, 1)}

class PredictiveRiskAgent:
    name = "Predictive Risk Agent"
    def run(self, v, anomaly, fault):
        risk = 8
        risk += max(0, v["engine_temperature"] - 95) * 1.2
        risk += max(0, 35 - v["oil_pressure"]) * 1.1
        risk += max(0, v["vibration"] - 1.5) * 9
        risk += max(0, v["coolant_temperature"] - 95) * 0.9
        risk += 22 if anomaly else 0
        risk += 15 if fault != "Normal" else 0
        risk = min(100, round(risk))
        level = "Low" if risk < 30 else "Moderate" if risk < 60 else "High"
        return {"risk_score": risk, "risk_level": level}

class MaintenanceAdvisorAgent:
    name = "Maintenance Advisor Agent"
    def run(self, fault, risk, sensor_report):
        advice = {
            "Normal": ["Continue routine servicing and keep monitoring sensor trends."],
            "Overheating": ["Safely stop the vehicle if temperature continues rising.",
                            "After the engine cools, inspect coolant level, radiator and cooling fan."],
            "Low oil pressure": ["Stop the engine if the oil-pressure warning persists.",
                                 "Check oil level and arrange an oil-pressure inspection."],
            "Engine misfire": ["Avoid hard acceleration.",
                               "Arrange inspection of spark plugs, ignition coils and fuel delivery."],
            "Cooling system fault": ["Check coolant level only when the engine is cold.",
                                     "Arrange inspection of hoses, thermostat, radiator and water pump."]
        }
        result = list(advice.get(fault, advice["Normal"]))
        if risk["risk_level"] == "High":
            result.insert(0, "High demo risk score: arrange a professional inspection promptly.")
        if sensor_report["alerts"]:
            result.append("Review the out-of-range sensor readings listed in the monitoring report.")
        return {"recommendations": result}

class AgentCoordinator:
    def __init__(self, models):
        self.models = models
        self.sensor = SensorMonitoringAgent()
        self.anomaly_agent = AnomalyDetectionAgent()
        self.diagnosis = FaultDiagnosisAgent()
        self.risk_agent = PredictiveRiskAgent()
        self.advisor = MaintenanceAdvisorAgent()

    def analyse(self, v):
        ordered = [v[k] for k in (
            "engine_temperature", "oil_pressure", "rpm",
            "vibration", "coolant_temperature", "battery_voltage"
        )]
        fault, confidence, anomaly = self.models.predict(ordered)
        sensor = self.sensor.run(v)
        anomaly_report = self.anomaly_agent.run(anomaly)
        diagnosis = self.diagnosis.run(fault, confidence)
        risk = self.risk_agent.run(v, anomaly, fault)
        advice = self.advisor.run(fault, risk, sensor)
        return {
            "sensors": v,
            "overall_status": "Critical" if risk["risk_level"] == "High" else
                              "Attention" if fault != "Normal" or sensor["alerts"] else "Healthy",
            "sensor_agent": sensor,
            "anomaly_agent": anomaly_report,
            "diagnosis_agent": diagnosis,
            "risk_agent": risk,
            "maintenance_agent": advice,
            "agents": [
                {"name": self.sensor.name, "result": sensor},
                {"name": self.anomaly_agent.name, "result": anomaly_report},
                {"name": self.diagnosis.name, "result": diagnosis},
                {"name": self.risk_agent.name, "result": risk},
                {"name": self.advisor.name, "result": advice},
            ],
            "model_note": "The classifier and risk score are demonstration models, not validated vehicle diagnostics."
        }
