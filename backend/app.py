from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import json
import sys
import traceback
import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Import the scraper and chatbot classes
from NEW_COMBINE_CODE import AcademiaScraper, GeminiAcademiaChatbot

app = Flask(__name__, static_folder='../frontend/build')
# Configure CORS with more specific settings
CORS(app, resources={r"/api/*": {"origins": "*", "supports_credentials": True}})

# Serve static files from the React frontend
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    if path != "" and os.path.exists(app.static_folder + '/' + path):
        return send_from_directory(app.static_folder, path)
    else:
        return send_from_directory(app.static_folder, 'index.html')

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')  # This is the email address
    password = data.get('password')
    use_saved = data.get('useSaved', False)
    
    logger.info(f"Login attempt: username={username}, use_saved={use_saved}")
    
    try:
        # Check if we should use saved data
        if use_saved and os.path.exists("academia_data.json"):
            logger.info("Using saved data")
            # Initialize chatbot with saved data
            global chatbot
            chatbot = GeminiAcademiaChatbot()
            success = chatbot.load_data('academia_data.json')
            
            if success:
                return jsonify({
                    "success": True,
                    "message": "Loaded saved data successfully"
                })
            else:
                logger.error("Failed to load saved data")
                return jsonify({
                    "success": False,
                    "message": "Failed to load saved data"
                }), 400
        else:
            # Scrape new data
            logger.info("Scraping new data")
            global academia_scraper
            academia_scraper = AcademiaScraper(username, password)
            success = academia_scraper.scrape_data()
            
            if success:
                academia_scraper.save_data('academia_data.json')
                
                # Initialize chatbot
                chatbot = GeminiAcademiaChatbot()
                chatbot.load_data('academia_data.json')
                
                return jsonify({
                    "success": True,
                    "message": "Data scraped and saved successfully"
                })
            else:
                logger.error("Failed to scrape data")
                return jsonify({
                    "success": False,
                    "message": "Failed to scrape data. Using sample data instead."
                }), 400
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}"
        }), 500

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json
    message = data.get('message')

    if not message:
        return jsonify({"error": "Message is required"}), 400

    try:
        response = chatbot.send_message(message)
        return jsonify({"response": response})
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    # Check for API key
    if not os.getenv("GEMINI_API_KEY"):
        logger.warning("GEMINI_API_KEY not found in environment variables.")
        logger.warning("Please create a .env file with your API key from https://ai.google.dev/")
        logger.warning("Using a placeholder API key for testing")
        os.environ["GEMINI_API_KEY"] = "PLACEHOLDER_API_KEY"
    
    # Run the Flask app
    port = int(os.environ.get("PORT", 5000))
    logger.info(f"Starting server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=True)
