from flask import Flask, render_template, request, send_file
from google.oauth2 import service_account
import gspread, io, os, json

app = Flask(__name__)

SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
SHEET_URL = "https://docs.google.com/spreadsheets/d/1oa_vYeGraV9xrGSWiHHqc_OdsrbmjlzuOwzTUEX4sR8/edit"

def make_client():
    # Prefer env var in production; fall back to local JSON file for your laptop
    if os.getenv("GOOGLE_CREDENTIALS"):
        creds_info = json.loads(os.environ["GOOGLE_CREDENTIALS"])
        creds = service_account.Credentials.from_service_account_info(creds_info, scopes=SCOPES)
    else:
        # local dev only: keep a file named service_account.json next to app.py
        creds = service_account.Credentials.from_service_account_file("service_account.json", scopes=SCOPES)
    return gspread.authorize(creds)

def get_sheet_data():
    sheet = make_client().open_by_url(SHEET_URL).sheet1
    return sheet.get_all_records(head=2)

@app.route("/", methods=["GET"])
def index():
    query = request.args.get("q", "").strip().lower()
    results = []
    if query:
        data = get_sheet_data()
        results = [row for row in data if any(query in str(v).lower() for v in row.values())]
    return render_template("index.html", results=results, query=query)

@app.route("/vcf/<name>")
def download_vcf(name):
    data = get_sheet_data()
    contact = next((r for r in data if r.get("Name of Police Personnel") == name), None)
    if not contact:
        return "Contact not found", 404

    vcf = f"""BEGIN:VCARD
VERSION:3.0
FN:{contact.get('Name of Police Personnel')}
TEL;TYPE=CELL:{contact.get('Contact No')}
TITLE:{contact.get('Designation')}
ORG:Valiyathura Police Station
END:VCARD
"""
    return send_file(io.BytesIO(vcf.encode("utf-8")), mimetype="text/vcard",
                     as_attachment=True, download_name=f"{contact.get('Name of Police Personnel')}.vcf")

if __name__ == "__main__":
    app.run(debug=True)
