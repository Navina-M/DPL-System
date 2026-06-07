import re
import html as html_lib
from typing import Dict, List, Tuple

PATTERNS = {
    "email": {
        "pattern": r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b',
        "label": "Email Address",
        "category": "Personal Information",
        "risk_score": 10,
        "color": "#FFD700",
        "text_color": "#000"
    },
    "phone": {
        # FIXED: Lookbehinds broken down into exact fixed-widths to prevent compilation errors
        "pattern": r'(?<!\d)(?<!(?i:acc\s))(?<!(?i:account\s))(?<!(?i:a/c\s))(?<!(?i:acc\.\s))(?<!(?i:no\.\s))(?<!(?i:no\s))(?:\+91[\-\s]?)?[6-9]\d{9}(?!\d)',
        "label": "Mobile Number",
        "category": "Personal Information",
        "risk_score": 15,
        "color": "#87CEEB",
        "text_color": "#000"
    },
    "dob": {
        "pattern": r'\b(?:0?[1-9]|[12]\d|3[01])[-/.](?:0?[1-9]|1[0-2])[-/.](?:19|20)\d{2}\b',
        "label": "Date of Birth",
        "category": "Personal Information",
        "risk_score": 20,
        "color": "#FFB6C1",
        "text_color": "#000"
    },
    "aadhaar": {
        "pattern": r'\b[2-9]\d{3}[\s\-]?\d{4}[\s\-]?\d{4}\b',
        "label": "Aadhaar Number",
        "category": "Government Identifiers",
        "risk_score": 50,
        "color": "#FF4444",
        "text_color": "#fff"
    },
    "pan": {
        "pattern": r'(?i)\b[A-Z]{5}[0-9]{4}[A-Z]\b',
        "label": "PAN Number",
        "category": "Government Identifiers",
        "risk_score": 40,
        "color": "#FF8C00",
        "text_color": "#fff"
    },
    "passport": {
        "pattern": r'(?i)\b[A-Z][1-9][0-9]{7}\b',
        "label": "Passport Number",
        "category": "Government Identifiers",
        "risk_score": 45,
        "color": "#FF6347",
        "text_color": "#fff"
    },
    "driving_license": {
        "pattern": r'(?i)\b[A-Z]{2}[\-\s]?\d{2}[\-\s]?\d{4}[\-\s]?\d{7}\b',
        "label": "Driving License",
        "category": "Government Identifiers",
        "risk_score": 35,
        "color": "#FFA500",
        "text_color": "#000"
    },
    "voter_id": {
        "pattern": r'(?i)\b[A-Z]{3}\d{7}\b',
        "label": "Voter ID",
        "category": "Government Identifiers",
        "risk_score": 35,
        "color": "#FF7F50",
        "text_color": "#000"
    },
    "credit_card": {
        "pattern": r'\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|3(?:0[0-5]|[68][0-9])[0-9]{11}|6(?:011|5[0-9]{2})[0-9]{12})\b',
        "label": "Credit Card Number",
        "category": "Financial Information",
        "risk_score": 60,
        "color": "#DC143C",
        "text_color": "#fff"
    },
    "bank_account": {
        # FIXED: Replaced the single variable-width lookbehind with individual, explicit fixed-width lookbehinds
        "pattern": r'\b(?:[0-9]{9}|[0-9]{11,18}|(?<=(?i:acc\s))[6-9]\d{9}|(?<=(?i:account\s))[6-9]\d{9}|(?<=(?i:a/c\s))[6-9]\d{9}|(?<=(?i:saving\s))[6-9]\d{9}|(?<=(?i:current\s))[6-9]\d{9}|(?<=(?i:sbi\s))[6-9]\d{9}|(?<=(?i:hdfc\s))[6-9]\d{9}|(?<=(?i:icici\s))[6-9]\d{9}|(?<=(?i:axis\s))[6-9]\d{9})\b',
        "label": "Bank Account Number",
        "category": "Financial Information",
        "risk_score": 50,
        "color": "#B22222",
        "text_color": "#fff"
    },
    "ifsc": {
        "pattern": r'(?i)\b[A-Z]{4}0[A-Z0-9]{6}\b',
        "label": "IFSC Code",
        "category": "Financial Information",
        "risk_score": 30,
        "color": "#CD853F",
        "text_color": "#fff"
    },
    "upi": {
        "pattern": r'\b[a-zA-Z0-9._\-]+@(?!gmail|yahoo|outlook|hotmail|icloud|live|proton|mail)[a-zA-Z0-9._\-]+\b',
        "label": "UPI ID",
        "category": "Financial Information",
        "risk_score": 25,
        "color": "#DAA520",
        "text_color": "#000"
    },
    "ip_address": {
        "pattern": r'\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b',
        "label": "IP Address",
        "category": "Network Information",
        "risk_score": 20,
        "color": "#9370DB",
        "text_color": "#fff"
    },
    "url": {
        "pattern": r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+(?:[/?#]\S*)?',
        "label": "URL",
        "category": "Network Information",
        "risk_score": 10,
        "color": "#BA55D3",
        "text_color": "#fff"
    },
    "password": {
        "pattern": r'(?i)(?:password|passwd|pwd)\s*[:=]\s*(\S+)',
        "label": "Password",
        "category": "Credentials",
        "risk_score": 70,
        "color": "#8B0000",
        "text_color": "#fff"
    },
    "api_key": {
        "pattern": r'(?i)(?:api[_\-]?key|apikey|secret[_\-]?key|access[_\-]?key|auth[_\-]?token)\s*[:=]?\s*([A-Za-z0-9\-_]{16,})',
        "label": "API Key / Token",
        "category": "Credentials",
        "risk_score": 70,
        "color": "#800000",
        "text_color": "#fff"
    },
    "aws_key": {
        "pattern": r'\bAKIA[0-9A-Z]{16}\b',
        "label": "AWS Access Key",
        "category": "Credentials",
        "risk_score": 70,
        "color": "#8B0000",
        "text_color": "#fff"
    },
    "employee_id": {
        "pattern": r'(?i)\b(?!GP[A])(?:EMP|EID|EMPID|EI)[\-/]?[0-9]{4,8}\b',
        "label": "Employee ID",
        "category": "Business Information",
        "risk_score": 25,
        "color": "#708090",
        "text_color": "#fff"
    },
    "salary": {
        "pattern": r'(?i)(?:salary|ctc|package|compensation|pay)\s*[:=]?\s*((?:INR|Rs\.?|₹)?\s*[\d,]+(?:\.\d{2})?)',
        "label": "Salary / CTC",
        "category": "Business Information",
        "risk_score": 35,
        "color": "#556B2F",
        "text_color": "#fff"
    },
    "confidential": {
        "pattern": r'(?i)\b(?:confidential|proprietary|internal[\s\-]?use[\s\-]?only|top[\s\-]?secret|restricted|not[\s\-]?for[\s\-]?distribution)\b',
        "label": "Confidential Keyword",
        "category": "Business Information",
        "risk_score": 40,
        "color": "#2F4F4F",
        "text_color": "#fff"
    },
}

RISK_THRESHOLDS = {
    "Low": (0, 50),
    "Medium": (51, 150),
    "High": (151, 300),
    "Critical": (301, float("inf")),
}


def detect_sensitive_info(text: str) -> Dict:
    results = {}
    total_score = 0
    matches_map = {}

    for key, config in PATTERNS.items():
        matches = list(re.finditer(config["pattern"], text))
        flat_matches = []
        
        for m in matches:
            if m.groups():
                matched_str = m.group(1) if m.group(1) else m.group(0)
            else:
                matched_str = m.group(0)
            
            if matched_str:
                flat_matches.append(matched_str.strip())
                
        flat_matches = [m for m in flat_matches if m]

        if flat_matches:
            score = config["risk_score"] * len(flat_matches)
            results[key] = {
                "label": config["label"],
                "category": config["category"],
                "count": len(flat_matches),
                "matches": list(set(flat_matches))[:5],
                "risk_score": score,
                "color": config["color"],
                "text_color": config["text_color"],
            }
            total_score += score
            for match in set(flat_matches):
                if match and len(match) > 2:
                    matches_map[match] = {
                        "color": config["color"],
                        "text_color": config["text_color"],
                        "label": config["label"],
                    }

    risk_level = "Low"
    for level, (low, high) in RISK_THRESHOLDS.items():
        if low <= total_score <= high:
            risk_level = level
            break

    categories = {}
    for key, info in results.items():
        cat = info["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(info)

    return {
        "detections": results,
        "categories": categories,
        "total_score": total_score,
        "risk_level": risk_level,
        "matches_map": matches_map,
    }


def redact_text(text: str, matches_map: Dict) -> str:
    redacted = text
    sorted_matches = sorted(matches_map.keys(), key=len, reverse=True)
    for match in sorted_matches:
        if len(match) <= 4:
            replacement = "*" * len(match)
        else:
            visible = max(4, len(match) // 4)
            replacement = "*" * (len(match) - visible) + match[-visible:]
        redacted = redacted.replace(match, replacement)
    return redacted


def highlight_text(text: str, matches_map: Dict) -> str:
    safe_text = html_lib.escape(text)
    sorted_matches = sorted(matches_map.keys(), key=len, reverse=True)

    for match in sorted_matches:
        if not match or len(match) < 3:
            continue
        escaped_match = re.escape(html_lib.escape(match))
        config = matches_map[match]
        replacement = (
            f'<mark style="background-color:{config["color"]};'
            f'color:{config["text_color"]};padding:1px 3px;border-radius:3px;" '
            f'title="{config["label"]}">{html_lib.escape(match)}</mark>'
        )
        safe_text = re.sub(escaped_match, replacement, safe_text)

    return safe_text.replace("\n", "<br>")