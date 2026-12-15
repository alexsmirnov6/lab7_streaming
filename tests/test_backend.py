import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from backend import classify


class RulesTest(unittest.TestCase):
    def test_title_precedes_team_description(self):
        result = classify("Junior DevOps", "В команде senior-инженеры, работаем из офиса")
        self.assertEqual((result["grade"], result["work_format"]), ("junior", "офис"))

    def test_hybrid_with_remote_days(self):
        result = classify("Ведущий SRE", "<p>Гибридный график, два дня удалённо</p>")
        self.assertEqual((result["grade"], result["work_format"]), ("lead", "гибрид"))

    def test_missing_markers(self):
        result = classify("DevOps", "Поддержка Kubernetes и мониторинга")
        self.assertEqual((result["grade"], result["work_format"]), ("unknown", "не указано"))
