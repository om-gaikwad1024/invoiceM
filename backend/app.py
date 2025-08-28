from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
import requests
import os
import json
import PyPDF2
import re
from datetime import datetime
import logging
from bs4 import BeautifulSoup  # Add this import
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import time

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create directories
os.makedirs('pdfs', exist_ok=True)
os.makedirs('data', exist_ok=True)

# Sample passenger data (replace with actual data)
PASSENGER_DATA = [
    {"ticket_number": "2172860848782", "first_name": "Ashar", "last_name": "Ahmed"},
    {"ticket_number": "2173425250895", "first_name": "PRASOON", "last_name": "YADAV"},
    {"ticket_number": "2173420960092", "first_name": "VICTOR", "last_name": "WAGNER"},
    {"ticket_number": "2173420770687", "first_name": "NAYAN", "last_name": "KHANNA"},
    {"ticket_number": "2175905535614", "first_name": "KAUSHIK", "last_name": "BANERJEE"},
    {"ticket_number": "2175904917328", "first_name": "MANJUNATHA SWAMY", "last_name": "DINNIMATH"},
    {"ticket_number": "2175413770504", "first_name": "SOUMYA", "last_name": "PARVATIYAR"},
    {"ticket_number": "2173079287333", "first_name": "RAGHAV", "last_name": "SALLY"},
    {"ticket_number": "2173078482499", "first_name": "VIKAS", "last_name": "SAINI"}
]

# In-memory storage for demo
invoices_db = {}
for passenger in PASSENGER_DATA:
    ticket = passenger['ticket_number']
    invoices_db[ticket] = {
        'passenger': passenger,
        'download_status': 'pending',
        'parse_status': 'pending',
        'pdf_path': None,
        'parsed_data': None,
        'error_message': None
    }

def download_invoice(ticket_number, first_name, last_name):
    """Download and extract invoice data from Thai Airways portal"""
    try:
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Step 1: Get the search page
        portal_url = "https://thaiair.thaiairways.com/ETAXPrint/pages/passengerPages/passengerHomePage.jsp"
        response = session.get(portal_url, timeout=30)
        
        if response.status_code != 200:
            return None, "Could not access portal"
        
        # Step 2: Submit search form
        form_data = {
            'ticketNumber': ticket_number,
            'firstName': first_name.upper(),
            'lastName': last_name.upper()
        }
        
        search_response = session.post(portal_url, data=form_data, timeout=30)
        
        # Step 3: Parse results
        soup = BeautifulSoup(search_response.text, 'html.parser')
        
        # Check for no records
        if 'no record' in search_response.text.lower():
            return None, "Invoice not found"
        
        # Find the results table
        table = soup.find('table')
        if not table:
            return None, "No results found"
        
        # Extract invoice data from table
        rows = table.find_all('tr')
        for row in rows:
            cells = row.find_all('td')
            if len(cells) >= 7 and ticket_number in row.get_text():
                invoice_data = {
                    'invoice_number': cells[1].get_text().strip(),
                    'date': cells[6].get_text().strip(),
                    'airline': 'Thai Airways International',
                    'amount': cells[5].get_text().strip().replace(',', ''),
                    'gstin': '07AAAJT0025A1ZT'
                }
                return invoice_data, None
        
        return None, "Invoice data not found in results"
        
    except requests.exceptions.RequestException as e:
        return None, f"Network error: {str(e)}"
    except Exception as e:
        return None, f"Error: {str(e)}"

def extract_invoice_data_from_page(driver):
    """Extract invoice data directly from the webpage"""
    try:
        invoice_data = {
            'invoice_number': 'N/A',
            'date': 'N/A',
            'airline': 'Thai Airways International',
            'amount': '0',
            'gstin': 'N/A'
        }
        
        # Extract invoice number
        try:
            invoice_no_element = driver.find_element(By.XPATH, "//td[contains(text(), 'Invoice No.')]/following-sibling::td")
            invoice_data['invoice_number'] = invoice_no_element.text.strip()
        except:
            pass
        
        # Extract date
        try:
            date_element = driver.find_element(By.XPATH, "//td[contains(text(), 'Invoice Date')]/following-sibling::td")
            invoice_data['date'] = date_element.text.strip()
        except:
            pass
        
        # Extract GST number
        try:
            gst_element = driver.find_element(By.XPATH, "//td[contains(text(), 'GST No.')]/following-sibling::td")
            invoice_data['gstin'] = gst_element.text.strip()
        except:
            pass
        
        # Extract total amount (look for GST Total row)
        try:
            amount_element = driver.find_element(By.XPATH, "//td[contains(text(), 'GST Total')]/following-sibling::td[last()]")
            amount_text = amount_element.text.strip()
            # Clean the amount (remove currency symbols, keep only numbers and decimal)
            amount_clean = re.sub(r'[^\d.,]', '', amount_text)
            if amount_clean:
                invoice_data['amount'] = amount_clean
        except:
            # Try alternative amount extraction
            try:
                total_element = driver.find_element(By.XPATH, "//td[contains(text(), 'Total')]/following-sibling::td[last()]")
                amount_text = total_element.text.strip()
                amount_clean = re.sub(r'[^\d.,]', '', amount_text)
                if amount_clean:
                    invoice_data['amount'] = amount_clean
            except:
                pass
        
        return invoice_data
        
    except Exception as e:
        logger.error(f"Error extracting data from page: {e}")
        return None

def parse_pdf(pdf_path):
    """Extract key information from PDF"""
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            content = ""
            for page in pdf_reader.pages:
                content += page.extract_text()
        
        # Enhanced regex patterns for Thai Airways invoices
        invoice_patterns = {
            'invoice_number': [
                r'Invoice\s*(?:No|Number)[:\s]*([A-Z0-9]+)',
                r'Tax\s*Invoice[:\s]*([A-Z0-9]+)',
                r'Receipt[:\s]*([A-Z0-9]+)'
            ],
            'date': [
                r'Date[:\s]*(\d{1,2}/\d{1,2}/\d{4})',
                r'Invoice\s*Date[:\s]*(\d{1,2}/\d{1,2}/\d{4})',
                r'(\d{1,2}\s+\w+\s+\d{4})'
            ],
            'amount': [
                r'Total[:\s]*(?:Amount[:\s]*)?(?:Rs\.?|₹|INR)?[\s]*([0-9,]+\.?\d*)',
                r'Grand\s*Total[:\s]*(?:Rs\.?|₹|INR)?[\s]*([0-9,]+\.?\d*)',
                r'Amount[:\s]*(?:Rs\.?|₹|INR)?[\s]*([0-9,]+\.?\d*)'
            ],
            'gstin': [
                r'GSTIN[:\s]*([A-Z0-9]{15})',
                r'GST\s*No[:\s]*([A-Z0-9]{15})',
                r'Tax\s*Registration[:\s]*([A-Z0-9]{15})'
            ]
        }
        
        parsed_data = {
            'invoice_number': 'N/A',
            'date': 'N/A',
            'airline': 'Thai Airways International',
            'amount': '0',
            'gstin': 'N/A'
        }
        
        # Try multiple patterns for each field
        for field, patterns in invoice_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, content, re.IGNORECASE)
                if match:
                    parsed_data[field] = match.group(1).strip()
                    break
        
        # Clean up amount (remove commas, keep only numbers and decimal)
        if parsed_data['amount'] != '0':
            parsed_data['amount'] = re.sub(r'[^\d.,]', '', parsed_data['amount'])
        
        return parsed_data, None
    
    except Exception as e:
        logger.error(f"Error parsing PDF {pdf_path}: {str(e)}")
        return None, str(e)

@app.route('/api/passengers', methods=['GET'])
def get_passengers():
    """Get all passenger records with their statuses"""
    result = []
    for ticket, data in invoices_db.items():
        result.append({
            'ticket_number': ticket,
            'passenger': data['passenger'],
            'download_status': data['download_status'],
            'parse_status': data['parse_status'],
            'error_message': data['error_message'],
            'parsed_data': data['parsed_data']
        })
    return jsonify(result)

@app.route('/api/download/<ticket_number>', methods=['POST'])
def download_invoice_api(ticket_number):
    if ticket_number not in invoices_db:
        return jsonify({'error': 'Passenger not found'}), 404
    
    passenger = invoices_db[ticket_number]['passenger']
    invoices_db[ticket_number]['download_status'] = 'downloading'
    
    result, error = download_invoice(
        ticket_number, 
        passenger['first_name'], 
        passenger['last_name']
    )
    
    if result:  # Success - got invoice data
        invoices_db[ticket_number]['download_status'] = 'success'
        invoices_db[ticket_number]['parsed_data'] = result
        invoices_db[ticket_number]['parse_status'] = 'success'
        invoices_db[ticket_number]['error_message'] = None
        return jsonify({'status': 'success', 'message': 'Invoice extracted successfully', 'data': result})
    else:  # Error
        invoices_db[ticket_number]['download_status'] = 'failed'
        invoices_db[ticket_number]['error_message'] = error
        return jsonify({'status': 'failed', 'message': error}), 400

@app.route('/api/parse/<ticket_number>', methods=['POST'])
def parse_invoice_api(ticket_number):
    """Parse invoice for a specific passenger - now mostly handled during download"""
    if ticket_number not in invoices_db:
        return jsonify({'error': 'Passenger not found'}), 404
    
    if invoices_db[ticket_number]['download_status'] != 'success':
        return jsonify({'error': 'Invoice not downloaded yet'}), 400
    
    # If already parsed during download
    if invoices_db[ticket_number]['parse_status'] == 'success':
        return jsonify({'status': 'success', 'data': invoices_db[ticket_number]['parsed_data']})
    
    # If PDF exists, try parsing it
    pdf_path = invoices_db[ticket_number]['pdf_path']
    if pdf_path and os.path.exists(pdf_path):
        parsed_data, error = parse_pdf(pdf_path)
        
        if parsed_data:
            invoices_db[ticket_number]['parse_status'] = 'success'
            invoices_db[ticket_number]['parsed_data'] = parsed_data
            invoices_db[ticket_number]['error_message'] = None
            return jsonify({'status': 'success', 'data': parsed_data})
        else:
            invoices_db[ticket_number]['parse_status'] = 'failed'
            invoices_db[ticket_number]['error_message'] = error
            return jsonify({'status': 'failed', 'message': error}), 400
    else:
        return jsonify({'error': 'No PDF available to parse'}), 400

@app.route('/api/invoices', methods=['GET'])
def get_invoices():
    """Get all successfully parsed invoices"""
    invoices = []
    for ticket, data in invoices_db.items():
        if data['parse_status'] == 'success' and data['parsed_data']:
            invoice = data['parsed_data'].copy()
            invoice['ticket_number'] = ticket
            invoice['passenger_name'] = f"{data['passenger']['first_name']} {data['passenger']['last_name']}"
            invoices.append(invoice)
    
    return jsonify(invoices)

@app.route('/api/summary', methods=['GET'])
def get_summary():
    """Get summary statistics"""
    total_passengers = len(invoices_db)
    downloaded = sum(1 for data in invoices_db.values() if data['download_status'] == 'success')
    parsed = sum(1 for data in invoices_db.values() if data['parse_status'] == 'success')
    
    airline_totals = {}
    total_amount = 0
    
    for data in invoices_db.values():
        if data['parse_status'] == 'success' and data['parsed_data']:
            parsed_data = data['parsed_data']
            try:
                amount = float(parsed_data.get('amount', '0'))
                airline = parsed_data.get('airline', 'Unknown')
                
                if airline not in airline_totals:
                    airline_totals[airline] = 0
                airline_totals[airline] += amount
                total_amount += amount
            except (ValueError, TypeError):
                continue
    
    return jsonify({
        'total_passengers': total_passengers,
        'downloaded': downloaded,
        'parsed': parsed,
        'airline_totals': airline_totals,
        'total_amount': int(total_amount)
    })


@app.route('/api/high-value-invoices', methods=['GET'])
def get_high_value_invoices():
    """Get high-value invoices above a certain threshold (Bonus feature)"""
    # Get threshold from query parameter, default to 20000
    threshold = int(request.args.get('threshold', 20000))
    
    high_value_invoices = []
    
    for ticket, data in invoices_db.items():
        if data['parse_status'] == 'success' and data['parsed_data']:
            amount_str = data['parsed_data']['amount']
            try:
                amount = int(amount_str) if amount_str != 'N/A' and amount_str.isdigit() else 0
            except:
                amount = 0
            
            if amount >= threshold:
                invoice = data['parsed_data'].copy()
                invoice['ticket_number'] = ticket
                invoice['passenger_name'] = f"{data['passenger']['first_name']} {data['passenger']['last_name']}"
                invoice['amount_numeric'] = amount
                high_value_invoices.append(invoice)
    
    # Sort by amount descending
    high_value_invoices.sort(key=lambda x: x['amount_numeric'], reverse=True)
    
    return jsonify({
        'threshold': threshold,
        'count': len(high_value_invoices),
        'total_value': sum(invoice['amount_numeric'] for invoice in high_value_invoices),
        'invoices': high_value_invoices
    })

@app.route('/api/pdf/<ticket_number>', methods=['GET'])
def get_pdf(ticket_number):
    """Serve PDF file"""
    if ticket_number not in invoices_db:
        return jsonify({'error': 'Passenger not found'}), 404
    
    pdf_path = invoices_db[ticket_number]['pdf_path']
    if not pdf_path or not os.path.exists(pdf_path):
        return jsonify({'error': 'PDF not found'}), 404
    
    return send_file(pdf_path, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)