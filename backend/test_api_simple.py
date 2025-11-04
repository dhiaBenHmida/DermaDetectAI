import requests
import json

# Create a simple test image (1x1 transparent PNG)
test_image_base64 = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII='

# Prepare the request
data = {
    'image': f'data:image/png;base64,{test_image_base64}',
    'isUploadedImage': True
}

try:
    print('Testing skin analysis endpoint...')
    response = requests.post('http://localhost:8000/api/analyze', json=data, timeout=120)
    print(f'Status: {response.status_code}')
    
    if response.status_code == 200:
        result = response.json()
        print('Analysis completed successfully!')
        
        # Check if chatbot questions are available
        if 'data' in result and 'chatbot_questions' in result['data']:
            chatbot_data = result['data']['chatbot_questions']
            print(f'Chatbot available: {chatbot_data.get("available", False)}')
            if chatbot_data.get('available'):
                questions = chatbot_data.get("questions", [])
                print(f'Number of questions: {len(questions)}')
                for i, q in enumerate(questions):
                    print(f'  Q{i+1}: {q.get("question", "No question")}')
            else:
                print(f'Chatbot error: {chatbot_data.get("error", "Unknown")}')
        else:
            print('No chatbot questions found in response')
    else:
        print(f'Error: {response.text}')
        
except Exception as e:
    print(f'Request failed: {e}') 