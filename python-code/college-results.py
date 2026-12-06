import html

# Sample results data (in real life this would come from a database like DynamoDB)
RESULTS = {
    "101": {"name": "Rahul Sharma",  "marks": {"AWS": 88, "Python": 76, "Networking": 91}},
    "102": {"name": "Priya Verma",   "marks": {"AWS": 95, "Python": 89, "Networking": 84}},
    "103": {"name": "Amit Kumar",    "marks": {"AWS": 35, "Python": 62, "Networking": 58}},
    "104": {"name": "Sneha Patel",   "marks": {"AWS": 72, "Python": 81, "Networking": 69}},
    "105": {"name": "Arjun Singh",   "marks": {"AWS": 64, "Python": 38, "Networking": 77}},
}
PASS_MARK = 40


def page(body):
    """Wrap content in a simple mobile-friendly HTML page."""
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "text/html"},
        "body": f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>College Results</title>
<style>
  body {{ font-family: Arial, sans-serif; max-width: 480px; margin: 40px auto; padding: 0 16px; }}
  h1 {{ color: #232f3e; }}
  input, button {{ font-size: 18px; padding: 10px; width: 100%; box-sizing: border-box; margin-top: 10px; }}
  button {{ background: #ff9900; border: none; color: white; cursor: pointer; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 16px; }}
  td, th {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
  .pass {{ color: green; font-weight: bold; }}
  .fail {{ color: red; font-weight: bold; }}
  small {{ color: #888; }}
</style></head>
<body>
<h1>Semester Results</h1>
{body}
<p><small>Served by AWS Lambda - no servers!</small></p>
</body></html>""",
    }


def lambda_handler(event, context):
    # Roll number comes from the URL (?roll=101) or from a console test event {"roll": "101"}
    params = event.get("queryStringParameters") or {}
    roll = str(params.get("roll") or event.get("roll") or "").strip()

    # No roll number yet: show the search form
    if not roll:
        return page("""
<form method="get">
  <input name="roll" placeholder="Enter roll number (e.g. 101)" required>
  <button type="submit">Check Result</button>
</form>""")

    print(f"Result requested for roll number: {roll}")   # appears in CloudWatch Logs

    student = RESULTS.get(roll)
    if not student:
        return page(f"""
<p class="fail">No result found for roll number {html.escape(roll)}.</p>
<a href="?">Try again</a>""")

    marks = student["marks"]
    total = sum(marks.values())
    percentage = round(total / len(marks), 1)
    passed = all(m >= PASS_MARK for m in marks.values())
    status = '<span class="pass">PASS</span>' if passed else '<span class="fail">FAIL</span>'

    rows = "".join(f"<tr><td>{subject}</td><td>{score}</td></tr>" for subject, score in marks.items())

    return page(f"""
<p><b>Name:</b> {student['name']}<br><b>Roll No:</b> {roll}</p>
<table>
  <tr><th>Subject</th><th>Marks</th></tr>
  {rows}
  <tr><th>Total</th><th>{total}</th></tr>
</table>
<p><b>Percentage:</b> {percentage}%<br><b>Result:</b> {status}</p>
<a href="?">Check another result</a>""")