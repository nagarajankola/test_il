from flask import Flask, request, jsonify
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime
import os

app = Flask(__name__)

# MongoDB connection
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://inmadmin:xwjvbZ57821zxVFGh@10.26.1.2:27017/admin?authMechanism=DEFAULT&authSource=admin&directConnection=true')
DATABASE_NAME = os.getenv('DATABASE_NAME', 'Test_DB_AI')

try:
    client = MongoClient(MONGO_URI)
    db = client[DATABASE_NAME]
    collection = db.raw_issues
    print(f"Connected to MongoDB: {DATABASE_NAME}")
except Exception as e:
    print(f"Error connecting to MongoDB: {e}")

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "timestamp": datetime.utcnow().isoformat()})

@app.route('/issues', methods=['POST'])
def create_issue():
    """
    POST API to accept data from frontend and store in raw_issues collection
    """
    try:
        # Get JSON data from request
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        # Add timestamp to the data
        data['created_at'] = datetime.utcnow()
        data['updated_at'] = datetime.utcnow()
        
        # Insert data into MongoDB collection
        result = collection.insert_one(data)
        
        # Return success response with the inserted ID
        return jsonify({
            "message": "Issue created successfully",
            "id": str(result.inserted_id),
            "data": {**data, "_id": str(result.inserted_id)}
        }), 201
        
    except Exception as e:
        return jsonify({"error": f"Failed to create issue: {str(e)}"}), 500

@app.route('/issues/<issue_id>', methods=['GET'])
def get_issue_by_id(issue_id):
    """
    GET API to fetch issue from DB based on ID
    """
    try:
        # Validate ObjectId format
        if not ObjectId.is_valid(issue_id):
            return jsonify({"error": "Invalid issue ID format"}), 400
        
        # Find the document by ID
        issue = collection.find_one({"_id": ObjectId(issue_id)})
        
        if not issue:
            return jsonify({"error": "Issue not found"}), 404
        
        # Convert ObjectId to string for JSON serialization
        issue['_id'] = str(issue['_id'])
        
        return jsonify({
            "message": "Issue retrieved successfully",
            "data": issue
        }), 200
        
    except Exception as e:
        return jsonify({"error": f"Failed to retrieve issue: {str(e)}"}), 500

@app.route('/issues', methods=['GET'])
def get_all_issues():
    """
    GET API to fetch all issues (bonus endpoint)
    """
    try:
        # Get query parameters for pagination
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
        skip = (page - 1) * limit
        
        # Find all documents with pagination
        issues = list(collection.find().skip(skip).limit(limit))
        total_count = collection.count_documents({})
        
        # Convert ObjectId to string for all issues
        for issue in issues:
            issue['_id'] = str(issue['_id'])
        
        return jsonify({
            "message": "Issues retrieved successfully",
            "data": issues,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total_count,
                "has_next": skip + limit < total_count
            }
        }), 200
        
    except Exception as e:
        return jsonify({"error": f"Failed to retrieve issues: {str(e)}"}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    # Run the Flask app
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('DEBUG', 'False').lower() == 'true'
    
    print(f"Starting Flask API server on port {port}")
    print("Available endpoints:")
    print("  POST /issues - Create a new issue")
    print("  GET /issues/<id> - Get issue by ID")
    print("  GET /issues - Get all issues (with pagination)")
    print("  GET /health - Health check")
    
    app.run(host='0.0.0.0', port=port, debug=debug)