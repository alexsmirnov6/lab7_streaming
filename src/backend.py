import json
import re
import time
from html import unescape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

GRADES = [
    ("lead", r"\b(?:team\s?lead|tech\s?lead|lead|тимлид\w*|руководител\w*|ведущ\w*)\b"),
    ("senior", r"\b(?:senior|sr|сеньор\w*|сениор\w*|старш\w*)\b"),
    ("middle", r"\b(?:middle|mid|мидл\w*|миддл\w*)\b"),
    ("junior", r"\b(?:junior|jr|джун\w*|младш\w*|стаж[её]р\w*)\b"),
]


def classify(name, description):
    title = name.casefold()
    body = re.sub("<[^>]+>", " ", unescape(description)).casefold().replace("ё", "е")
    grade = next((label for text in (title, body) for label, pattern in GRADES
                  if re.search(pattern, text)), "unknown")
    text = title + " " + body
    if re.search(r"\b(?:гибрид\w*|hybrid)\b", text):
        work = "гибрид"
    elif re.search(r"\b(?:удален\w*|дистанционн\w*|remote|из дома)\b", text):
        work = "удалённо"
    elif re.search(r"\b(?:в офисе|из офиса|офисный формат|on[- ]?site)\b", text):
        work = "офис"
    else:
        work = "не указано"
    return {"grade": grade, "work_format": work, "model": "devops-regex-v1"}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/classify":
            self.send_error(404)
            return
        row = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        time.sleep(1)
        result = json.dumps(classify(row["name"], row["description"])).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(result)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
