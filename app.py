from flask import Flask, render_template, request
import requests
import os
import zipfile

from preprocess.sentiment_analysis import analyze_emails
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'

email_categories = {}
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/fileupload', methods=['GET', 'POST'])
def fileupload():
    if request.method == 'POST':
        # Check if the user has uploaded a file
        if 'file' not in request.files:
            return 'No file part', 400
        file = request.files['file']
        
        # If no file is selected
        if file.filename == '':
            return 'No selected file', 400
        
        # If the file is a ZIP file
        if file and file.filename.endswith('.zip'):
            # Send the file to the endpoint
            # files = {'file': (file.filename, file.stream, 'application/zip')}
            print(file.filename)

            filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            file.save(filepath)

            # Check if there is any `.xls` file in the zip
            xls_files = [file for file in filepath if file.endswith('.xlsx')]

            # Read zip contents after saving
            file_list = []
            file_contents = {}
            with zipfile.ZipFile(filepath, 'r') as zip_ref:
                file_list = zip_ref.namelist()

                if not file_list:
                    return "Zip file is empty"

                for fname in file_list:
                    with zip_ref.open(fname) as f:
                        try:
                            file_contents[fname] = f.read().decode('utf-8')
                        except UnicodeDecodeError:
                            file_contents[fname] = "[Binary File or undecodable content]"

            #analyze_emails(file_list, file_contents)
            # Show list of files in zip
            return render_template('files_in_zip.html',
                                   files=file_list,
                                   file_contents=file_contents,
                                   selected_file=file_list[0] if file_list else None)

        else:
            return 'Please upload a ZIP file.', 400
    return render_template('emailuploader.html')

@app.route('/dashboard', methods=['POST'])
def analyze():
    file = request.files.get('file')
    if not file or file.filename == '':
        return 'No selected file', 400
    if not file.filename.endswith('.zip'):
        return 'Please upload a ZIP file.', 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    file.save(filepath)

    with zipfile.ZipFile(filepath, 'r') as zip_ref:
        file_list = zip_ref.namelist()
        file_contents = {}
        if not file_list:
            return "Zip file is empty"
        for fname in file_list:
            with zip_ref.open(fname) as f:
                try:
                    file_contents[fname] = f.read().decode('utf-8')
                except UnicodeDecodeError:
                    file_contents[fname] = "[Binary File or undecodable content]"

    # Run analysis function
    email_categories, non_complaince_matrix = analyze_emails(file_list, file_contents)

    # Return an analysis result page or redirect as needed
    total_emails = count_all_values(email_categories)
    print(f"Total values: {total_emails}")
    return render_template('dashboard.html',
                                   total_emails=total_emails,
                                   total_complaint_emails=len(email_categories["compliance"]),
                                   total_noncomplaint_emails=len(email_categories["non_compliance"]),
                                   secrecy_count=len(non_complaince_matrix["Secrecy"]),
                                   Market_manipulation=len(non_complaince_matrix["Market_manipulation"]),
                                   Market_bribery=len(non_complaince_matrix["Market_bribery"]),
                                   Change_in_communication=len(non_complaince_matrix["Change_in_communication"]),
                                   Complaints=len(non_complaince_matrix["Complaints"]),
                                   Employee_ethics=len(non_complaince_matrix["Employee_ethics"]),
                                   data=email_categories,
                                   non_complaince_matrix=non_complaince_matrix)


def count_all_values(d):
    count = 0
    for value in d.values():
        if isinstance(value, dict):
            count += count_all_values(value)
        elif isinstance(value, list):
            count += len(value)
        else:
            count += 1
    return count

if __name__ == '__main__':
    app.run(debug=True)
