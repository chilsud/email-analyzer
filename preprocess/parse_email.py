import email

def extract_email_data(raw_email):

    msg = email.message_from_string(raw_email)

    # Access headers
    print(f"Subject: {msg['subject']}")
    print(f"From: {msg['from']}")

    # Iterate through parts (for multipart emails)
    for part in msg.walk():
        print(f"  Part {part.get_content_type()}")
        # Only look at the actual content parts, skip the main multipart containers
        if part.get_content_maintype() == 'multipart':
            continue

        # Check for attachments
        if part.get('Content-Disposition') is not None:
            filename = part.get_filename()
            print(f"\nAttachment found: {filename}, Type: {part.get_content_type()}")

        # Check for body content
        elif part.get_content_type() in ('text/plain', 'text/html'):
            content = part.get_payload(decode=True).decode(part.get_content_charset() or 'utf-8', errors='ignore')
            print(f"\nBody Content Type: {part.get_content_type()}")
            print(content[:100] + '...') # Print first 100 characters for brevity

