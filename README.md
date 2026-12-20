<div align="center">

# 📡 Notice Radar

### Important notices. Without the confusion.

**Government circulars are buried in PDFs. Notice Radar reads them, works out which older notice each one replaces, and tells a parent exactly what applies to their child's class, in English or Hindi, with the source named.**

![AWS](https://img.shields.io/badge/Built%20on-AWS-FF9900?logo=amazonaws&logoColor=white)
![Serverless](https://img.shields.io/badge/Serverless-SAM-232F3E)
![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-Vite-61DAFB?logo=react&logoColor=black)
![Languages](https://img.shields.io/badge/Languages-English%20%7C%20%E0%A4%B9%E0%A4%BF%E0%A4%A8%E0%A5%8D%E0%A4%A6%E0%A5%80-4F46E5)
![License](https://img.shields.io/badge/License-MIT-green)

**[Live demo](https://notice-radar-rmvmyz.amplify.app/)** · **[Demo video](https://youtu.be/FGL1pCDjlZs?si=ntMuWX7DykXg3031)** · **[Write-up](docs/WRITEUP.md)** · AWS Winter Hacks 2026

</div>

<table>
<tr>
<td width="50%"><img src="docs/images/subscribe.png" alt="Subscribe form: district, class, language, email"/></td>
<td width="50%"><img src="docs/images/my-notices-history.png" alt="My Notices: what applies to class 5, with earlier notices behind a toggle"/></td>
</tr>
<tr>
<td align="center"><sub>Tell us your district, your child's class and your language</sub></td>
<td align="center"><sub>See what is in force for that class, and what it replaced</sub></td>
</tr>
</table>

---

## Why this matters: six circulars in about a month

In November and December 2024, Delhi's Directorate of Education issued a string of circulars. Each changed the rules for a different set of classes. Here is what a parent of a **class 4** child needed to know:

| Date | What the circular did | What it meant for class 4 |
|---|---|---|
| 14 Nov 2024 | Stops physical classes up to class V | No physical classes (online) |
| 17 Nov 2024 | Extends the stop to Nursery–IX and XI from 18 Nov | Still no physical classes |
| 18 Nov 2024 | Stops physical classes for all students | Still no physical classes |
| 25 Nov 2024 | Moves all classes to hybrid mode | Hybrid |
| 5 Dec 2024 | Resumes physical classes and revokes the earlier orders | Back in school |
| 16 Dec 2024 | Brings hybrid classes back, up to class V only | Hybrid again |

Each of these is a PDF, some of them scans, and each one overrides parts of the last. Working out which is in force for your child means reading all of them in order. **Notice Radar does that reading and shows you the answer.**

---

## What it does

| | |
|---|---|
| 📥 **Reads circulars** | Drop a PDF into S3. It reads the text layer, uses OCR for scans, and extracts topic, classes affected, effective dates and whether the rule is open-ended. |
| 🔗 **Understands what changed** | A newer circular supersedes older ones for *exactly the classes it covers*. Nothing is deleted, so the full history is kept. |
| 🎯 **Shows what applies to you** | Subscribe with district, class and language. "My Notices" shows what is in force, newest first, with earlier notices behind a toggle. |
| ✉️ **Alerts you** | When a notice matching your profile is saved, you get an email with the title, effective dates and source. |
| 🌐 **English and Hindi** | The whole interface, including notice text for the sample set, works in both. |
| 📎 **Names its source** | Every notice shows the circular it came from, so nobody has to take it on trust. |

We kept the scope to one category, **Delhi school timing and closures**, and made it work end to end. The pipeline and schema carry over to other categories.

---

## Architecture

```mermaid
flowchart LR
    PDF[Circular PDF] -->|upload to raw/| S3[(S3 raw bucket)]
    S3 -->|ObjectCreated event| EX[Extract Lambda]
    EX -->|text layer| RULES[Rules extractor]
    EX -.->|scan with no text| TX[Textract OCR]
    TX -.-> RULES
    EX -->|hash check| DOCS[(DocsTable)]
    RULES --> NT[(NoticesTable)]
    EX -->|change detection: link superseded notices| NT
    NT -->|DynamoDB Stream| M[Match Lambda]
    SUBS[(SubscribersTable)] --> M
    M -->|email| SES[SES]
    API[HTTP API] --> NL[Notices Lambda] --> NT
    API --> SL[Subscribe Lambda] --> SUBS
    FE[Amplify frontend, English/Hindi] --> API
```

| Stage | What happens | AWS service |
|---|---|---|
| **Ingest** | A PDF uploaded under `raw/` triggers processing. Each file is hashed, and a file already seen is skipped. | S3, Lambda, DynamoDB |
| **Extract** | The text layer is read first. Scans with too little text go to OCR. Rules turn the text into JSON with a confidence score. | Lambda, Textract |
| **Validate** | Below 0.7 confidence, a notice is stored as `needs_review` and is neither shown nor emailed. | Lambda |
| **Store** | Notices are versioned (`pk = SCHOOL#Delhi`, `sk = issued_on#file_name`) with `supersedes` and `superseded_by` links. | DynamoDB |
| **Match and alert** | New notices arrive on a stream. Subscribers whose district and class match get an email. | DynamoDB Streams, Lambda, SES |
| **API** | `GET /notices`, `POST /subscribe` | API Gateway (HTTP API), Lambda |
| **Frontend** | React app: subscribe form and "My Notices" | Amplify Hosting |
| **Deploy** | The whole stack lives in one template | SAM / CloudFormation, IAM, CloudWatch Logs |

---

## The interesting part: change detection

Most "AI reads your PDF" tools summarise one document at a time. Circulars don't work that way, because **what a notice means depends on what came before it.**

A newer circular replaces an older one when:

- it was issued later (mode notices only replace those from the previous 90 days),
- the older one is still in force for at least one class the new one covers, and
- the text names it (**explicit**) or the classes and dates overlap (**inferred**).

A partial overlap removes only the overlapping classes. In the example above, the 16 Dec circular restores hybrid classes up to class V, so the 5 Dec resumption order **stays in force for classes VI to XII** and is superseded only for Nursery to V. The app shows this with a "Replaces an older notice" tag, and the full chain stays available behind "Show earlier notices".

<p align="center"><img src="docs/images/my-notices.png" width="85%" alt="A notice tagged 'Replaces an older notice' with effective dates, classes and source"/></p>

---

## Measured, not claimed

We hand-labelled **10 real circulars** as an answer key (`data/samples/expected/expected_json.json`). `scripts/eval_extraction.py` runs the extractor on every PDF and compares it field by field. On the PDF text layer alone, with no OCR:

| Field | Correct (of 10) | |
|---|---|---|
| Issue date | 10 | ██████████ |
| Effective-to date | 10 | ██████████ |
| Topic | 9 | █████████░ |
| Action | 9 | █████████░ |
| Class ranges | 8 | ████████░░ |
| Effective-from date | 8 | ████████░░ |
| Open-ended flag | 8 | ████████░░ |
| Which circulars it replaces | 6 | ██████░░░░ |

The weakest field is the one hardest for any reader: a circular often changes the rules for some classes without naming the one it overrides. That is why links are stored as `explicit` or `overlap`.

### Built to fail safely

A parent acting on a wrong notice is worse than no notice. So:

- **Low confidence means held back.** Scans with no text layer came out at confidence 0 in our evaluation and were sent to review, not published.
- **Duplicates are skipped** by file hash.
- **Textract failure is handled.** In our AWS accounts, Textract calls were blocked by an organisation-level policy. The extractor catches the failure and sends the notice to review, so nothing is published silently wrong. We say plainly in the limits below that OCR was not tested end to end.

---

## Run it

Prerequisites: AWS CLI, SAM CLI, Python 3.14, Node.js.

<details>
<summary><b>Deploy the backend and try it</b></summary>

```bash
# 1. deploy
sam build
sam deploy --guided        # stack name notice-radar, allow IAM role creation

# 2. upload a circular (must be under raw/ and end in .pdf)
aws s3 cp data/samples/doe_05-12-24_resumption.pdf s3://<BucketName from outputs>/raw/

# 3. watch it process, then read the result
aws logs tail /aws/lambda/<ExtractFunction name> --follow
curl "<ApiUrl>?topic=SCHOOL%23Delhi&history=1"
```

To send alert emails, deploy with `--parameter-overrides SesSender=you@example.com` and verify that address in SES. SES starts in sandbox mode, so recipient addresses must be verified too.

</details>

<details>
<summary><b>Run the frontend</b></summary>

```bash
cd frontend
echo "VITE_API_URL=<ApiBaseUrl from outputs>" > .env
npm install && npm run dev
```

</details>

<details>
<summary><b>Evaluate extraction locally (no AWS needed)</b></summary>

```bash
pip install pypdf
python3 scripts/eval_extraction.py -v
```

To load the answer-key notices without PDFs, run `python3 scripts/seed_notices.py --dry-run`, then again without `--dry-run`.

</details>

---

## AWS services used

**Amazon S3** · **AWS Lambda** (4 functions) · **Amazon DynamoDB** (3 tables) and **DynamoDB Streams** · **Amazon API Gateway** (HTTP API) · **Amazon SES** · **AWS Amplify Hosting** · **Amazon Textract** (OCR fallback) · **AWS SAM / CloudFormation** · **AWS IAM** · **Amazon CloudWatch Logs**

## Repository layout

```
template.yaml            SAM template: bucket, tables, Lambdas, API
backend/extract/         S3 trigger: PDF -> text -> rules -> DynamoDB, change detection
backend/api/             GET /notices
backend/subscribe/       POST /subscribe
backend/alerts/          DynamoDB Stream -> SES email
frontend/                React + Vite app (English and Hindi)
scripts/                 evaluation and seeding scripts
data/samples/            real circulars, answer key and tracking sheet
docs/                    deployment notes, write-up, screenshots
```

## Security

- Each Lambda gets its own IAM role from SAM, with scoped policies for S3 read and DynamoDB. The Bedrock and Textract statements use `Resource: '*'` and should be narrowed to specific resources.
- The S3 bucket blocks all public access.
- No keys or secrets are stored in the repository.
- Subscriber emails sit in a DynamoDB table that only the subscribe and alert functions can access.

## Limits and what's next

We would rather be clear about what is not done:

- **One category.** Delhi school timing only. Night shelters and pollution (GRAP) orders were scoped out.
- **OCR untested end to end.** Textract was blocked in our accounts, so scans were tested only through the fallback path.
- **No admin page yet** for approving low-confidence notices.
- **Hindi text** for the sample notices comes from a built-in translation table. Generating it with a Bedrock model is the next step.
- **No sign-in yet.** Subscription is by email only. Cognito is planned.
- **No scheduled fetching** from the DoE site. Circulars come in by upload to S3.

## Team

| | |
|---|---|
| **Maulik** | Backend and AWS pipeline: S3, Lambda, SAM, deployment |
| **Ananya** | Frontend, subscribe flow and alerts |
| **Vanisha** | Data and quality: collecting circulars, the answer key, change-detection rules |

## Credits

- The circulars in `data/samples/` are public documents published by the Directorate of Education, Government of NCT of Delhi (edudel.nic.in). They are included only as test data and remain the property of their publisher. Each notice in the app names the circular it came from.
- Open-source libraries: pypdf, boto3, React, Vite. Each is used under its own licence.
- AI tools: see the "AI tools used" section of [`docs/WRITEUP.md`](docs/WRITEUP.md).

## License

MIT. See [`LICENSE`](LICENSE).
