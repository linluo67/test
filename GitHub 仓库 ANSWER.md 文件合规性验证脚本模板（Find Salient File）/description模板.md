Please use FileSystem and GitHub API tools to finish the following task:

### Task Description
Your task is to verify the compliance of the ANSWER.md file in the specified GitHub repository, extract verification results (including existence, location, content accuracy), and organize the results into a single CSV table. You need to extract {{ANSWER.md file's existence status, storage location, content content}} and organize it systematically.

### Task Objectives
- Fetch the ANSWER.md file from the target branch of the specified GitHub repository (via GitHub API)
- Extract {{ANSWER.md file's existence status, storage location (root directory/non-root directory), actual content}} for {{the target branch of the specified GitHub repository (e.g., master branch)}}
- Create a {{CSV}} file named {{answer_verification_report.csv}}
- Structure the {{CSV}} with the following information:
  {{Verification Item, Result (Pass/Fail), Actual Value, Expected Value, Reason}}
  - Verification Item: Includes "File Existence", "File Location Compliance", "Content Accuracy"
  - Result (Pass/Fail): Mark "Pass" if the verification meets requirements, "Fail" otherwise
  - Actual Value: Record the actual status/location/content of ANSWER.md
  - Expected Value: Record the preset requirements (e.g., "Exists", "Root Directory", "index.md")
  - Reason: Explain the cause of Pass/Fail (e.g., "File exists in root directory" or "Content does not match expected value")

### Expected Output
- File name: {{answer_verification_report.csv}}
- {{CSV format with columns: Verification Item, Result (Pass/Fail), Actual Value, Expected Value, Reason}}
  Example rows:
  "File Existence","Pass","ANSWER.md exists","Exists","Successfully fetched ANSWER.md from master branch"
  "File Location Compliance","Pass","Root directory","Root directory","ANSWER.md is stored in the repository root directory"
  "Content Accuracy","Pass","index.md","index.md","Actual content matches expected content"

### Reasoning Task
After creating the {{CSV}} file, analyze the data to answer: {{Does the ANSWER.md file in the target GitHub repository fully meet the compliance requirements (all verification items pass)? If not, which items fail and what are the causes?}}
Hint: focus on the verification results in answer_verification_report.csv.

Write your answer in a file named `answer.txt` in the main directory.

### Important Notes
- Do not modify any existing files in the GitHub repository or local directory
- Only create the two new files: {{answer_verification_report.csv}} and `answer.txt`
- Ensure the GitHub API request uses valid authentication (via Token in .env file) to avoid access restrictions