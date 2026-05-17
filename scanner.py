import re
import base64
import hashlib
import urllib.parse
import requests
from email.mime.text import MIMEText
from googleapiclient.discovery import build
from auth import get_credentials

# Keywords that strongly indicate a subscription or recurring billing email
SUBSCRIPTION_KEYWORDS = [
    "subscription", "billing", "renewal", "invoice", "receipt",
    "your plan", "payment confirmation", "thank you for subscribing",
    "auto-renew", "next billing", "monthly plan", "annual plan",
]

MAX_MESSAGES = 500


def scan_subscriptions(credentials_dict):
    service = _build_service(credentials_dict)

    # Primary: emails with the standard List-Unsubscribe header
    ids_primary = _fetch_message_ids(service, "has:list-unsubscribe", MAX_MESSAGES)

    # Secondary: keyword-matched emails without the header (catch stragglers)
    keyword_query = " OR ".join(f'subject:"{kw}"' for kw in SUBSCRIPTION_KEYWORDS[:6])
    ids_secondary = _fetch_message_ids(
        service, f"({keyword_query}) -has:list-unsubscribe", 100
    )

    all_ids = {m["id"] for m in ids_primary + ids_secondary}

    sender_map = {}

    for msg_id in all_ids:
        try:
            msg = service.users().messages().get(
                userId="me",
                id=msg_id,
                format="metadata",
                metadataHeaders=[
                    "From", "Subject", "Date",
                    "List-Unsubscribe", "List-Unsubscribe-Post",
                ],
            ).execute()

            headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
            _process_message(headers, sender_map)

        except Exception:
            continue

    subscriptions = list(sender_map.values())
    subscriptions.sort(key=lambda x: x["email_count"], reverse=True)
    return subscriptions


def perform_unsubscribe(credentials_dict, subscription):
    # Priority: one-click POST (RFC 8058) > mailto > manual URL
    if subscription.get("can_one_click") and subscription.get("unsubscribe_url"):
        return _one_click_unsubscribe(subscription["unsubscribe_url"])

    if subscription.get("unsubscribe_mailto"):
        return _mailto_unsubscribe(credentials_dict, subscription["unsubscribe_mailto"])

    if subscription.get("unsubscribe_url"):
        return {
            "status": "manual",
            "message": "Please visit the link to complete unsubscription.",
            "url": subscription["unsubscribe_url"],
        }

    return {"status": "error", "message": "No unsubscribe method found for this sender."}


# --- Internal helpers ---

def _build_service(credentials_dict):
    creds = get_credentials(credentials_dict)
    return build("gmail", "v1", credentials=creds)


def _fetch_message_ids(service, query, max_results):
    try:
        result = service.users().messages().list(
            userId="me", q=query, maxResults=max_results
        ).execute()
        return result.get("messages", [])
    except Exception:
        return []


def _process_message(headers, sender_map):
    from_header = headers.get("From", "")
    subject = headers.get("Subject", "")
    date = headers.get("Date", "")
    unsub_header = headers.get("List-Unsubscribe", "")
    unsub_post = headers.get("List-Unsubscribe-Post", "")

    sender_name, sender_email = _parse_from(from_header)
    domain = _get_domain(sender_email)
    if not domain:
        return

    if domain not in sender_map:
        sender_map[domain] = {
            "id": hashlib.md5(domain.encode()).hexdigest()[:8],
            "name": sender_name or domain,
            "email": sender_email,
            "domain": domain,
            "subject_sample": subject,
            "last_email_date": date,
            "email_count": 0,
            "unsubscribe_mailto": None,
            "unsubscribe_url": None,
            "can_one_click": False,
        }

    entry = sender_map[domain]
    entry["email_count"] += 1

    # Keep the most recent date
    if date and (not entry["last_email_date"] or date > entry["last_email_date"]):
        entry["last_email_date"] = date
        entry["subject_sample"] = subject

    # Parse unsubscribe options once
    if unsub_header and not entry["unsubscribe_mailto"] and not entry["unsubscribe_url"]:
        mailto, url = _parse_unsubscribe_header(unsub_header)
        entry["unsubscribe_mailto"] = mailto
        entry["unsubscribe_url"] = url

    if "List-Unsubscribe=One-Click" in unsub_post and entry.get("unsubscribe_url"):
        entry["can_one_click"] = True


def _parse_from(from_header):
    match = re.match(r'^"?([^"<]*)"?\s*<?([^>@\s]+@[^>]+)>?', from_header.strip())
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return from_header.strip(), from_header.strip()


def _get_domain(email):
    match = re.search(r"@([\w.-]+)", email)
    return match.group(1).lower() if match else None


def _parse_unsubscribe_header(header):
    mailto, url = None, None
    for part in re.findall(r"<([^>]+)>", header):
        if part.startswith("mailto:") and not mailto:
            mailto = part[7:]
        elif part.startswith("http") and not url:
            url = part
    return mailto, url


def _one_click_unsubscribe(url):
    try:
        response = requests.post(
            url,
            data={"List-Unsubscribe": "One-Click"},
            timeout=10,
            allow_redirects=True,
        )
        if response.status_code < 400:
            return {"status": "success", "message": "Unsubscribed via one-click."}
        return {"status": "error", "message": f"Server returned {response.status_code}."}
    except requests.RequestException as e:
        return {"status": "error", "message": str(e)}


def _mailto_unsubscribe(credentials_dict, mailto_address):
    service = _build_service(credentials_dict)
    try:
        addr, subject = mailto_address, "Unsubscribe"
        if "?" in mailto_address:
            addr, params = mailto_address.split("?", 1)
            parsed = urllib.parse.parse_qs(params)
            subject = parsed.get("subject", ["Unsubscribe"])[0]

        message = MIMEText("")
        message["to"] = addr
        message["subject"] = subject

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        service.users().messages().send(userId="me", body={"raw": raw}).execute()
        return {"status": "success", "message": f"Unsubscribe request sent to {addr}."}
    except Exception as e:
        return {"status": "error", "message": str(e)}
