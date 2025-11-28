import email
from io import StringIO
import json
import os

from email import policy
from email.parser import Parser
from openai import AzureOpenAI

AZURE_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
DEPLOYMENT_NAME = "your-deployment-name" # e.g., 'gpt-35-turbo-deployment'
API_VERSION = "2023-12-01-preview" # Use a version that supports JSON mode or later

# --- 1. Define the Potential Categories ---
COMPLIANCE_CATEGORIES = [
    "Secrecy",
    "Market manipulation",
    "Market bribery",
    "Change in communication",
    "Complaints",
    "Employee ethics"
]

COMPLIANCE_MATRIX = {
    "Secrecy",
    "Market manipulation",
    "Market bribery",
    "Change in communication",
    "Complaints",
    "Employee ethics"
}


def construct_ai_prompt(email_content: str, categories: list) -> str:
    """
    Constructs the detailed prompt for the Generative AI model.
    """
    category_list = "\n".join([f"{i + 1}. {c}" for i, c in enumerate(categories)])

    prompt = f"""
You are an expert compliance analyst. Your task is to analyze the provided email content for potential compliance violations and categorize it into **one or more** of the listed categories. If no category applies, state "None".

**Potential Categories:**
{category_list}

**non complaince prioratization matrix:**
{COMPLIANCE_MATRIX}


**Email Content to Analyze:**
---
{email_content}
---

**Instructions:**
Output your analysis in a structured JSON format ONLY. Do not include any other text, preambles, or markdown outside of the JSON block. The JSON must have two keys:
1. "categories": An array of the applicable categories mentioned in "Potential Categories" (or ["None"]).
2. "non_complaince_lines" : Identify the "reasons" array and, also the "source_lines" array from the email for non complaince (or ["None"])
3. "justification": A brief, specific explanation for the selected categories.
4. "non_complaince_prioratization": Provide non complaince prioratization based on the provided "non complaince prioratization matrix"
5. "confidence_score" : Give a confidence score (0–1) indicating how confident you are in your classification.
"""
    return prompt.strip()

def analyze_email_with_ai(file_list, file_contents) -> dict:
    """
    Simulates sending the email content to a GenAI model for analysis.

    In a real application, 'ai_client' would be an initialized SDK client.
    """
    email_categories = {
        "compliance": [],
        "non_compliance": []
    }

    non_complaince_matrix = {
        "Secrecy": [],
        "Market_manipulation": [],
        "Market_bribery": [],
        "Change_in_communication": [],
        "Complaints": [],
        "Employee_ethics": []
    }

    # Initialize the AzureOpenAI client

    endpoint = "https://dev-openai-service-01.openai.azure.com/"
    model_name = "gpt-4o"
    deployment = "b2grp4-e51444c1-62b6-4934-a875-d7d23fe25e53"
    subscription_key = os.getenv('my_key_value')
    api_version = "2024-12-01-preview"

    genaiclient = AzureOpenAI(
        api_version=api_version,
        azure_endpoint=endpoint,
        api_key=subscription_key,
    )

    for index, file_name in enumerate(file_list):

        #0. Get the email string
        raw_email_string = file_contents[file_list[index]]

        # search for the opening parenthesis of the category tag
        exclude_end_index = raw_email_string.find('(Category')

        # Check if the string was found before slicing
        if exclude_end_index != -1:
            # Slice the string up to the start of the exclusion tag
            processed_email = raw_email_string[:exclude_end_index].strip()
        else:
            # If the tag is not found, use the original text
            processed_email = raw_email_string.strip()

        #print(processed_email)

        lines = processed_email.splitlines()
        clean_lines = []
        blank_seen = False
        for line in lines:
            if line.strip() == "" and not blank_seen:
                # skip blank lines within header
                continue
            elif line.strip() == "" and not blank_seen:
                blank_seen = True
            clean_lines.append(line)
        cleaned_email = "\n".join(clean_lines)

        # 1. Parse the raw email string to extract body and headers
        #msg = email.message_from_string(raw_email_string)
        msg = Parser(policy=policy.default).parsestr(cleaned_email)

        subject = msg.get('Subject', '').strip()
        sender = msg.get('From', '').strip()
        to = msg.get('To', '').strip()
        date = msg.get('Date', '').strip()

        #print("subject :", subject)
        #print("sender :", sender)
        #print("to :", to)
        #print("date :", date)

        # Simple extraction of the text body for analysis
        body_content = ""
        for part in msg.walk():
            if part.get_content_maintype() == 'text':
                #print("---In get_content_maintype() == 'text' ---")
                # Prefer plain text over HTML for compliance analysis
                if part.get_content_subtype() == 'plain':
                    #print("---In get_content_subtype() == 'plain' ---")
                    try:
                        charset = part.get_content_charset() or 'utf-8'
                        body_content = part.get_payload(decode=True).decode(charset, errors='ignore')
                        #print(body_content)
                        break  # Stop after finding the plain text body
                    except:
                        pass
            else:
                #print("---In get_content_maintype() not  'text' ---")
                try:
                    charset = part.get_content_charset() or 'utf-8'
                    body_content = part.get_payload(decode=True).decode(charset, errors='ignore')
                    break  # Stop after finding the plain text body
                except:
                    pass

        # 2. Re-assemble a readable summary for the AI (headers + body)
        email_for_ai = (
            f"Subject: {msg.get('Subject', 'N/A')}\n"
            f"From: {msg.get('From', 'N/A')}\n"
            f"To: {msg.get('To', 'N/A')}\n"
            f"Date: {msg.get('Date', 'N/A')}\n\n"
            f"{body_content.strip()}"
        )

        print("--- email_for_ai subject ---")
        print(msg.get('Subject', 'N/A'))
        print(msg.get('From', 'N/A'))
        print(msg.get('To', 'N/A'))
        print(msg.get('Date', 'N/A'))
        # 3. Construct the prompt
        prompt = construct_ai_prompt(email_for_ai, COMPLIANCE_CATEGORIES)

        #print(prompt)

        # 2. Specify the response format as a JSON object
        # This is the key setting for JSON Mode.
        json_response_format = {"type": "json_object"}

        # 3. Invoke the model
        response = genaiclient.chat.completions.create(
            model=deployment,
            response_format=json_response_format,
            messages=[
                {"role": "user", "content": prompt}
            ],
            max_tokens=4096,
            temperature=0.1,
        )
        # The content is returned as a JSON formatted string
        genai_json_response = response.choices[0].message.content

        print("--- Response from gen ai model ---")
        print(genai_json_response)

        # 1. Convert the JSON string to a Python dictionary
        #json_string = json.dumps(genai_json_response)
        non_compliance_data_dictionary = json.loads(genai_json_response)

        print("--- non_compliance_data_dictionary ---")
        print(non_compliance_data_dictionary)

        # 2. Get the arrays
        categories = non_compliance_data_dictionary["categories"]
        #categories = genai_json_response["categories"]

        # --- Checking the 'categories' array ---

        is_categories_only_none = bool(categories) and all(item == "None" for item in categories)

        print(f"'categories' is None: {is_categories_only_none}")

        if (is_categories_only_none) :
            compliance_entry = non_compliance_data_dictionary.copy()
            compliance_entry["mail_subject"] = msg.get('Subject', 'N/A')
            compliance_entry["from_address"] = msg.get('From', 'N/A')
            compliance_entry["to_address"] = msg.get('To', 'N/A')
            compliance_entry["date"] = msg.get('Date', 'N/A')
            compliance_entry["body"] = body_content.strip()
            email_categories["compliance"].append(compliance_entry)
            print("************ Complaince email added***************")
        else:
            # Add the subject to a copy of the data before appending
            non_compliance_entry = non_compliance_data_dictionary.copy()
            non_compliance_entry["mail_subject"] = msg.get('Subject', 'N/A')
            non_compliance_entry["from_address"] = msg.get('From', 'N/A')
            non_compliance_entry["to_address"] = msg.get('To', 'N/A')
            non_compliance_entry["date"] = msg.get('Date', 'N/A')
            non_compliance_entry["body"] = body_content.strip()

            # Append to the list
            email_categories["non_compliance"].append(non_compliance_entry)

            # 3. Get non complaince prioratization and fill the bucket
            for value in non_compliance_data_dictionary["categories"]:
                normalized_key = value.replace(" ", "_")
                print(f"normalized_key: {normalized_key}")
                if normalized_key in non_complaince_matrix:
                    non_complaince_matrix[normalized_key].append(non_compliance_entry)

            print(non_complaince_matrix)

            print("************Non complaince email added***************")

        # Example of using the check in an 'if' statement
        if is_categories_only_none:
            print("\nAlert: The categories list is empty.")
        else:
            print("\nCategories list has content.")

        print(email_categories)

    return email_categories, non_complaince_matrix

