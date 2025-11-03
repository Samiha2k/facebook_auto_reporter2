from flask import Flask, render_template, request, jsonify, redirect, url_for, send_from_directory, abort
import os
import json
import threading
from main import FacebookAutoReporter
from config import Config

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

# Global variables for tracking
current_job = None
job_status = "idle"
results = []

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if request.method == 'POST':
        # Save settings
        settings_data = {
            'facebook_username': request.form['fb_username'],
            'facebook_password': request.form['fb_password'],
            'openai_api_key': request.form['openai_key'],
            'max_reports': int(request.form['max_reports']),
            'delay': int(request.form['delay'])
        }
        
        # Save to .env file or database
        with open('.env', 'w') as f:
            f.write(f"FACEBOOK_USERNAME={settings_data['facebook_username']}\n")
            f.write(f"FACEBOOK_PASSWORD={settings_data['facebook_password']}\n")
            f.write(f"OPENAI_API_KEY={settings_data['openai_api_key']}\n")
        
        return redirect(url_for('index'))
    
    return render_template('settings.html')

@app.route('/targets', methods=['GET', 'POST'])
def targets():
    if request.method == 'POST':
        targets_list = request.form['targets'].split('\n')
        targets_list = [t.strip() for t in targets_list if t.strip()]
        
        with open('data/targets.json', 'w') as f:
            json.dump(targets_list, f, indent=2)
        
        return redirect(url_for('targets'))
    
    # Load existing targets
    try:
        with open('data/targets.json', 'r') as f:
            targets_list = json.load(f)
    except:
        targets_list = []
    
    return render_template('targets.html', targets=targets_list)

@app.route('/start_job')
def start_job():
    global current_job, job_status
    
    if job_status == "running":
        return jsonify({'status': 'error', 'message': 'Job already running'})
    
    # Start reporting in background thread
    job_status = "running"
    current_job = threading.Thread(target=run_reporting_job)
    current_job.daemon = True
    current_job.start()
    
    return jsonify({'status': 'success', 'message': 'Job started'})

def run_reporting_job():
    global job_status, results
    
    try:
        # Initialize reporter
        reporter = FacebookAutoReporter()
        reporter.run_batch_reporting()
        job_status = "completed"
    except Exception as e:
        job_status = "error"
        print(f"Job error: {e}")

@app.route('/status')
def status():
    global job_status, results
    return jsonify({
        'status': job_status,
        'results_count': len(results)
    })

@app.route('/reports')
def reports():
    # Load generated reports
    report_files = []
    reports_dir = 'data/reports/'
    if os.path.exists(reports_dir):
        for file in os.listdir(reports_dir):
            if file.endswith(('.json', '.csv', '.xlsx', '.pdf')):
                report_files.append({
                    'name': file,
                    'path': f"data/reports/{file}"
                })
    
    return render_template('reports.html', reports=report_files)

@app.route('/download/<filename>')
def download_report(filename):
    try:
        return send_from_directory('data/reports', filename, as_attachment=True)
    except FileNotFoundError:
        abort(404)

@app.route('/view/<filename>')
def view_report(filename):
    # Simple viewer for different file types
    file_path = f"data/reports/{filename}"
    if not os.path.exists(file_path):
        abort(404)
    
    if filename.endswith('.json'):
        with open(file_path, 'r') as f:
            content = json.load(f)
        return jsonify(content)
    
    elif filename.endswith('.csv'):
        import pandas as pd
        df = pd.read_csv(file_path)
        return df.to_html(classes='table table-striped')
    
    else:
        return send_from_directory('data/reports', filename)

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return render_template('error.html', error="Page not found"), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('error.html', error="Internal server error"), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)