import os
from flask import Flask, render_template, request, flash, redirect
from werkzeug.utils import secure_filename

# Importing your logic modules
from resume_parser import extract_resume_content
from matcher import calculate_match_profile

app = Flask(__name__)
app.secret_key = "supersecretkey_for_flash_messages"  # Required for flashing errors

# Configuration
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {'pdf'}  # keep only pdf for now
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/", methods=["GET", "POST"])
def index():
    results = None

    if request.method == "POST":
        # 1. Check if file is present
        if 'resume' not in request.files:
            flash("No file part found")
            return redirect(request.url)

        file = request.files['resume']
        jd_text = request.form.get("job_description", "").strip()

        print("DEBUG: Resume filename =", file.filename)
        print("DEBUG: JD length =", len(jd_text))

        # 2. Validate inputs
        if file.filename == '':
            flash("No resume selected")
            return redirect(request.url)

        if not jd_text:
            flash("Please paste a job description")
            return redirect(request.url)

        # 3. Validate file type
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)

            try:
                # 4. Process resume
                resume_text = extract_resume_content(file_path)

                if not resume_text:
                    flash("Could not extract text from this PDF. It might be an image-based resume.")
                    return redirect(request.url)

                results = calculate_match_profile(resume_text, jd_text)

            except Exception as e:
                flash(f"An error occurred: {str(e)}")

            finally:
                # 5. Cleanup
                if os.path.exists(file_path):
                    os.remove(file_path)

    return render_template("index.html", results=results)


if __name__ == "__main__":
    app.run(debug=True)
