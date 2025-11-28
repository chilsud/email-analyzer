from genai.invoke_genai_model import analyze_email_with_ai


def analyze_emails(file_list, file_contents) -> dict:
    return analyze_email_with_ai(file_list, file_contents)



