# Module 11: Serverless with AWS Lambda

## Overview
In this module you build a small serverless web app, a **College Results Checker**, using AWS Lambda. A student enters a roll number and the function returns an HTML result page. It takes about 15 to 20 minutes.

**What is AWS Lambda?** A service that runs your code only when it is needed. You upload a function, and AWS handles the servers, scaling and patching. You pay only for the time your code runs, and the free tier covers this module.

**What is a Function URL?** A built-in HTTPS address for a Lambda function. It lets a browser call the function directly, so you don't need API Gateway for a simple page.

> **Prerequisite:** an AWS account and access to the Lambda console. No earlier modules are required. Use the AWS region of your choice and stay in it for all steps.

| Item | Value |
|------|-------|
| Function name | `college-results` |
| Runtime | Python 3.13 |
| Handler | `lambda_function.lambda_handler` |
| Source file | `python-code/college-results.py` (deployed as `lambda_function.py`) |
| Public access | Lambda Function URL (no API Gateway needed) |
| Logs | CloudWatch Logs (`/aws/lambda/college-results`) |

## How It Works

```
Browser --> Lambda Function URL --> Lambda (lambda_handler) --> HTML page
                                          |
                                          +--> CloudWatch Logs
```

- With no `?roll=` in the URL, the function returns a search form.
- With `?roll=101`, it looks up the student, then calculates the total, the percentage and PASS/FAIL (every subject must be at least 40).
- Unknown roll numbers return a "No result found" message. The input is HTML-escaped to prevent XSS.

## Function Code

The source is in `python-code/college-results.py`. In the console, paste it into `lambda_function.py`. The student data is hardcoded sample data. In production, read it from DynamoDB.

```python
import html

# Sample results data (in real life this would come from a database like DynamoDB)
RESULTS = {
    "101": {"name": "Rahul Sharma", "marks": {"AWS": 88, "Python": 76, "Networking": 91}},
    "102": {"name": "Priya Verma", "marks": {"AWS": 95, "Python": 89, "Networking": 84}},
    "103": {"name": "Amit Kumar", "marks": {"AWS": 35, "Python": 62, "Networking": 58}},
    "104": {"name": "Sneha Patel", "marks": {"AWS": 72, "Python": 81, "Networking": 69}},
    "105": {"name": "Arjun Singh", "marks": {"AWS": 64, "Python": 38, "Networking": 77}},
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

    print(f"Result requested for roll number: {roll}")  # appears in CloudWatch Logs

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
```

## Steps

### 1. Create the Lambda Function
1. Open the **Lambda Console** → **Create function**.
2. Choose **Author from scratch**.
3. Function name: `college-results`. Runtime: **Python 3.13**. Architecture: `x86_64`.
4. Leave the default execution role (it grants CloudWatch Logs access only).
5. Click **Create function**.

### 2. Add the Code
1. In the **Code** tab, open `lambda_function.py`.
2. Replace its contents with the code above.
3. Click **Deploy**.

### 3. Test in the Console
1. Click **Test** → **Create new test event**. Name it `roll101`.
2. Event sharing settings: keep **Private** (only you can use this event). **Shareable** saves it to the EventBridge schema registry so other IAM users in the account can reuse it. It isn't needed here.
3. Use this JSON:
   ```json
   { "roll": "101" }
   ```
4. Click **Test**. The response should have `statusCode` 200 and an HTML `body` containing `Rahul Sharma`.
5. Also try `{}` (search form) and `{"roll": "999"}` (not found).

### 4. Create a Function URL
1. Go to **Configuration** → **Function URL** → **Create function URL**.
2. Choose the auth type:
   - `AWS_IAM`: only authenticated IAM users and roles can call the URL. Requests must be signed, so a plain browser visit returns `403 Forbidden`.
   - `NONE`: Lambda does no IAM authentication, so the URL is public unless your function implements its own authorization. **Choose this for this module.**
3. Leave the other settings at their defaults and click **Save**.
4. Copy the Function URL (`https://<id>.lambda-url.<region>.on.aws/`) and open it in your browser. You should see the search form.
5. Check a result by typing a roll number in the form, or by appending `?roll=101` to the URL. Try 101 (PASS), 103 (FAIL) and 999 (not found).

> Auth type `NONE` makes the function public. This is fine for sample data like this. For real data, use `AWS_IAM` or put the function behind API Gateway and Cognito (Module 2 and Module 6).

### 5. View Logs
1. Go to **Monitor** → **View CloudWatch logs**.
2. Open the latest log stream. Each lookup prints `Result requested for roll number: <roll>`.

## Expected Results

| Roll | Name | Total | Percentage | Result |
|------|------|-------|-----------|--------|
| 101 | Rahul Sharma | 255 | 85.0% | PASS |
| 102 | Priya Verma | 268 | 89.3% | PASS |
| 103 | Amit Kumar | 155 | 51.7% | FAIL (AWS = 35) |
| 104 | Sneha Patel | 222 | 74.0% | PASS |
| 105 | Arjun Singh | 179 | 59.7% | FAIL (Python = 38) |

<details>
<summary><strong>CLI equivalent</strong></summary>

```bash
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# 1. Execution role (CloudWatch Logs only)
aws iam create-role --role-name college-results-role \
  --assume-role-policy-document '{
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "lambda.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  }' > /dev/null
aws iam attach-role-policy --role-name college-results-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
echo "Waiting for IAM role to propagate..."
sleep 10

# 2. Package and create the function
# Run from the aws/ folder; Lambda needs the file named lambda_function.py
cp python-code/college-results.py lambda_function.py
zip function.zip lambda_function.py
aws lambda create-function --function-name college-results \
  --runtime python3.13 --handler lambda_function.lambda_handler \
  --role arn:aws:iam::${ACCOUNT_ID}:role/college-results-role \
  --zip-file fileb://function.zip > /dev/null && echo "Created function"

# 3. Test invoke
aws lambda invoke --function-name college-results \
  --cli-binary-format raw-in-base64-out \
  --payload '{"roll": "101"}' response.json > /dev/null
cat response.json

# 4. Public Function URL
aws lambda create-function-url-config --function-name college-results \
  --auth-type NONE --query FunctionUrl --output text
aws lambda add-permission --function-name college-results \
  --statement-id FunctionURLAllowPublicAccess \
  --action lambda:InvokeFunctionUrl --principal "*" \
  --function-url-auth-type NONE > /dev/null
aws lambda add-permission --function-name college-results \
  --statement-id FunctionURLInvokeAllowPublicAccess \
  --action lambda:InvokeFunction --principal "*" \
  --invoked-via-function-url > /dev/null

# 5. Tail logs
aws logs tail /aws/lambda/college-results --follow
```

</details>

## What You Learned
- A Lambda function is a handler (`lambda_handler(event, context)`) that receives an **event** and returns a response.
- The same function can be tested with a console test event or called from a browser through a **Function URL**.
- Anything the function prints with `print()` appears in **CloudWatch Logs**.
- The function URL auth type controls who can call it: `AWS_IAM` for signed requests only, `NONE` for public access.
- Never trust user input: the function escapes the roll number with `html.escape()` before showing it, which prevents cross-site scripting (XSS).

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Function URL returns `403 Forbidden` | The resource policy is missing. Add both `InvokeFunctionUrl` and `InvokeFunction` permissions (see the CLI tab). The console adds them automatically when auth type is `NONE`. |
| `Unable to import module 'lambda_function'` | The file name or handler is wrong. The handler must match `<file name without .py>.lambda_handler`. |
| `AttributeError: 'int' object has no attribute 'strip'` | Old version of the code. Make sure the roll is wrapped in `str(...)`. |
| Page shows raw HTML text | The `Content-Type: text/html` header is missing from the response. |

## Cleanup

<details>
<summary><strong>CLI equivalent</strong></summary>

```bash
aws lambda delete-function-url-config --function-name college-results
aws lambda delete-function --function-name college-results && echo "Deleted Lambda function"

aws logs delete-log-group --log-group-name /aws/lambda/college-results && echo "Deleted log group"

aws iam detach-role-policy --role-name college-results-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam delete-role --role-name college-results-role && echo "Deleted IAM role"
```

</details>

> Lambda's free tier covers 1M requests and 400,000 GB-seconds per month, so this module costs nothing. Delete the Function URL anyway so the endpoint isn't left public.
