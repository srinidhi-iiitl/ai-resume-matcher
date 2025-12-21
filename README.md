AI Resume Matcher

AI Resume Matcher is a web application that compares a candidate’s resume with a job description and generates an ATS-style match score. It highlights matched skills, missing skills, and overall relevance using NLP techniques.

This project helps students and job seekers understand how well their resume aligns with a specific role.

🛠 Tech Stack

Backend

Python

Flask

Scikit-learn (TF-IDF, Cosine Similarity)

pdfplumber

Frontend

HTML

Tailwind CSS

Other

Regex-based NLP

Git & GitHub

✨ Key Features

📄 Upload resume in PDF format

📝 Paste any Job Description

🧠 Resume text extraction and cleaning

📊 ATS-style scoring system:

Overall Match Percentage

Skill Match Accuracy

Keyword Similarity

✅ Displays matched skills

❌ Highlights missing skills

🔐 Secure file handling with automatic cleanup

🚀 Getting Started
1. Clone the Repository
git clone https://github.com/srinidhi-iiitl/ai-resume-matcher.git
cd ai-resume-matcher

2. Create Virtual Environment
python -m venv venv
venv\Scripts\activate   # Windows

3. Install Dependencies
pip install flask pdfplumber scikit-learn

4. Run the Application
python app.py

5. Open in Browser
http://127.0.0.1:5000

🧠 How It Works

Resume PDF is uploaded by the user

Text is extracted and cleaned using NLP

Skills are detected using a predefined skill library

Semantic similarity is calculated using TF-IDF + Cosine Similarity

Final score is generated using weighted logic:

70% Skill Match

30% Keyword Similarity

📁 Folder Structure
ai-resume-matcher/
├── app.py                 # Flask application
├── matcher.py             # Matching & scoring logic
├── resume_parser.py       # Resume text extraction
├── skills.py              # Skill extraction & gap analysis
├── templates/
│   └── index.html         # Frontend UI
├── uploads/               # Temporary file storage
├── .gitignore
└── README.md

🎯 Use Cases

Resume optimization for ATS

Internship & placement preparation

NLP + Flask learning project

Portfolio project for freshers

🔮 Future Improvements

Support for DOCX resumes

Resume improvement suggestions

Skill importance weighting

Online deployment

Database integration
