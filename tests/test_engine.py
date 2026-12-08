import unittest
from core.engine import analyse_complaint, risk_sla_hours, normalize

class EngineTests(unittest.TestCase):
    def test_critical_risk(self):
        result = analyse_complaint("Exposed electric wire near school")
        self.assertEqual(result["risk"], "Critical")
    def test_high_risk(self):
        result = analyse_complaint("Large pothole near hospital")
        self.assertEqual(result["risk"], "High")
    def test_department(self):
        result = analyse_complaint("Water pipeline leakage near market")
        self.assertEqual(result["department"], "Water Supply")
    def test_sla_order(self):
        self.assertLess(risk_sla_hours("Critical"), risk_sla_hours("Low"))
    def test_normalize(self):
        self.assertEqual(normalize("  ROAD!!  Damage "), "road damage")

if __name__ == "__main__":
    unittest.main()
