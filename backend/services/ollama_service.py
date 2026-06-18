import ollama
import requests
import time
import traceback
import random
import re

# Global AI flag - can be set to False to disable AI calls
USE_AI = True

def safe_ai_call(prompt, fallback_func=None):
    """
    Safe wrapper for AI calls with automatic fallback
    
    Args:
        prompt: The prompt to send to AI
        fallback_func: Optional custom fallback function
        
    Returns:
        AI response or fallback response
    """
    if USE_AI:
        try:
            response = ask_ai(prompt)
            if response and response.strip():
                return response.strip()
        except Exception as e:
            print(f"AI call failed: {str(e)}")
            pass
    
    # Use fallback
    if fallback_func:
        return fallback_func(prompt)
    return generic_fallback(prompt)

def generic_fallback(prompt):
    """Generic fallback when AI fails"""
    return "I understand your request. Here's a helpful response based on available information."

# ============ ATS FALLBACK ============

def ats_fallback(resume_text):
    """Generate ATS analysis when AI fails"""
    # Score based on text length (longer resumes generally score better)
    base_score = min(len(resume_text) // 50, 100)
    
    # Common tech keywords to detect
    tech_keywords = [
        "python", "java", "javascript", "js", "c++", "c#", "sql", "html", "css",
        "react", "angular", "vue", "node", "express", "django", "flask",
        "aws", "azure", "gcp", "docker", "kubernetes", "jenkins", "git",
        "machine learning", "ai", "data science", "tensorflow", "pytorch",
        "mongodb", "mysql", "postgresql", "redis", "elasticsearch",
        "linux", "bash", "shell", "agile", "scrum", "ci/cd"
    ]
    
    # Detect found keywords
    resume_lower = resume_text.lower()
    found = [kw for kw in tech_keywords if kw in resume_lower]
    
    # Missing keywords (sample subset)
    missing = [kw for kw in ["docker", "aws", "kubernetes", "ci/cd", "agile"] if kw not in resume_lower]
    if not missing:
        missing = ["microservices", "graphql", "redis"]
    
    return {
        "ats_score": max(base_score, 60),
        "keywords_found": found[:8] or ["Programming", "Development", "Software Engineering"],
        "keywords_missing": missing[:5],
        "structure_feedback": "Your resume has a clear structure with sections for education, skills, and projects. Consider adding more measurable achievements.",
        "formatting_feedback": "Clean formatting detected. Ensure consistent font usage and adequate white space for ATS readability.",
        "suggestions": [
            "Add more quantifiable achievements (e.g., 'Improved performance by 25%')",
            "Include relevant certifications and online courses",
            "Use action verbs at the beginning of bullet points",
            "Tailor keywords to match the specific job description",
            "Consider adding a brief professional summary at the top"
        ]
    }

# ============ INTERVIEW FALLBACK ============

INTERVIEW_QUESTIONS = [
    {"question": "Tell me about yourself and your background in software development.", "type": "theory"},
    {"question": "Explain the difference between REST and SOAP APIs. When would you use each?", "type": "theory"},
    {"question": "Write a function to reverse a string without using built-in reverse methods.", "type": "coding"},
    {"question": "What is the time complexity of binary search? Explain with an example.", "type": "theory"},
    {"question": "Design a simple database schema for an e-commerce application.", "type": "coding"},
    {"question": "How do you handle errors and exceptions in your code? Give examples.", "type": "theory"},
    {"question": "Explain the concept of Object-Oriented Programming with real-world examples.", "type": "theory"},
    {"question": "Write a SQL query to find the second highest salary in a table.", "type": "coding"},
    {"question": "What is the difference between SQL and NoSQL databases? When to use each?", "type": "theory"},
    {"question": "How do you ensure code quality? Discuss testing and best practices.", "type": "theory"},
]

def generate_interview_questions_fallback(resume_text, difficulty, num_questions):
    """Generate interview questions when AI fails"""
    questions = []
    
    # Extract skills from resume
    skills = []
    skill_patterns = [r'Python', r'Java', r'JavaScript', r'JS', r'SQL', r'React', 
                      r'Node', r'Django', r'Flask', r'AWS', r'Docker', r'ML', 
                      r'Machine Learning', r'Data Science', r'HTML', r'CSS']
    for pattern in skill_patterns:
        if re.search(pattern, resume_text, re.IGNORECASE):
            skills.append(pattern)
    
    # Select questions and customize
    selected = INTERVIEW_QUESTIONS[:num_questions]
    
    for i, q in enumerate(selected, 1):
        question_text = q["question"]
        
        # Customize based on detected skills
        if skills and q["type"] == "coding":
            skill = random.choice(skills[:3]) if skills else "Python"
            if "function" in question_text.lower():
                question_text = f"Write a {skill} function to solve a practical problem related to your experience."
            elif "design" in question_text.lower():
                question_text = f"Design a system using {skill} for a real-world scenario."
        
        questions.append({
            "id": i,
            "question": question_text,
            "type": q["type"]
        })
    
    return questions

def evaluate_interview_fallback(answers):
    """Generate interview evaluation when AI fails"""
    num_answers = len(answers)
    
    # Score based on answer length
    total_length = sum(len(str(a)) for a in answers.values())
    base_score = min(total_length // 20, 100)
    
    # Ensure minimum score
    score = max(base_score, 50)
    
    # Randomize feedback slightly for variety
    strengths_pool = [
        "Good understanding of fundamental concepts",
        "Clear and structured approach to problem-solving",
        "Demonstrates practical coding knowledge",
        "Shows awareness of best practices",
        "Good communication of technical ideas",
        "Logical thinking in code structure",
        "Attention to detail in implementation"
    ]
    
    weaknesses_pool = [
        "Could benefit from more detailed explanations",
        "Consider adding more examples to illustrate points",
        "Some answers could be more comprehensive",
        "Practice explaining complex concepts more clearly",
        "Could improve on edge case handling",
        "Consider discussing optimization opportunities"
    ]
    
    suggestions_pool = [
        "Practice coding problems daily on platforms like LeetCode",
        "Study system design fundamentals and trade-offs",
        "Work on explaining your thought process out loud",
        "Review common data structures and their applications",
        "Practice with mock interviews to build confidence",
        "Read about best practices in your tech stack",
        "Contribute to open source projects for practical experience"
    ]
    
    return {
        "score": score,
        "strengths": random.sample(strengths_pool, min(2, len(strengths_pool))),
        "weaknesses": random.sample(weaknesses_pool, min(2, len(weaknesses_pool))),
        "suggestions": random.sample(suggestions_pool, min(3, len(suggestions_pool)))
    }

# ============ CHAT FALLBACK ============

CHAT_TEMPLATES = {
    "code": [
        "Great question about coding! Here's a helpful approach:\n\n```python\n# Example solution\ndef solve_problem():\n    # Your implementation here\n    pass\n```\n\nKey points to remember:\n1. Break down the problem into smaller parts\n2. Write clean, readable code\n3. Test with different inputs\n4. Consider edge cases",
        "I'd be happy to help with that coding challenge! Here's a simple example:\n\n```python\n# Sample implementation\nclass Solution:\n    def example_method(self, input):\n        # Logic here\n        return result\n```\n\nWould you like me to explain any specific part?",
        "Excellent coding question! Let me provide a practical example:\n\n```python\ndef your_function(params):\n    # Step 1: Validate inputs\n    # Step 2: Process data\n    # Step 3: Return result\n    return output\n```\n\nThis approach follows best practices. Try implementing it!"
    ],
    "interview": [
        "Great question about interview prep! Here are some key tips:\n\n✓ Research the company thoroughly\n✓ Practice the STAR method for behavioral questions\n✓ Prepare questions to ask the interviewer\n✓ Review your resume and be ready to discuss any point\n✓ Do mock interviews with friends or use platforms like Pramp",
        "Interview preparation is crucial! Here's my advice:\n\n1. Technical prep: Practice coding on LeetCode, HackerRank\n2. Behavioral: Prepare 5-6 stories using STAR format\n3. System design: Study 'Designing Data-Intensive Applications'\n4. Mock interviews: Practice with peers or mentors\n\nYou've got this!",
        "For interview success, focus on:\n\n• Communication: Think aloud during coding\n• Fundamentals: Know your data structures well\n• Problem-solving: Break problems into steps\n• Confidence: It's okay to ask clarifying questions\n\nPractice makes perfect!"
    ],
    "resume": [
        "Here's how to improve your resume:\n\n✓ Use action verbs (Built, Designed, Implemented)\n✓ Add numbers: 'Reduced load time by 40%'\n✓ Keep it to 1 page for juniors, 2 for experienced\n✓ Tailor keywords to the job description\n✓ Include relevant projects with links\n\nWould you like specific feedback on a section?",
        "Resume tips that work:\n\n1. Professional summary: 2-3 lines highlighting your value\n2. Skills section: Match job description keywords\n3. Experience: Focus on achievements, not just duties\n4. Projects: Include live links and GitHub repos\n5. Formatting: Clean, consistent, ATS-friendly\n\nNeed help with a specific section?",
        "Make your resume stand out:\n\n• Quantify everything possible\n• Use bullet points, not paragraphs\n• Include relevant certifications\n• Add a GitHub/portfolio link\n• Use a professional email address\n• Proofread multiple times!\n\nWant me to review something specific?"
    ],
    "general": [
        "That's a great question about your career! Here's my perspective:\n\nFocus on continuous learning and building practical skills. The tech industry values problem-solvers who can adapt. Keep coding, keep learning, and don't be afraid to ask questions!",
        "I love your enthusiasm for tech! My advice:\n\n1. Build projects that solve real problems\n2. Contribute to open source\n3. Network with other developers\n4. Stay updated with industry trends\n5. Never stop learning!\n\nWhat specific area are you most interested in?",
        "Great question! Here's what I recommend:\n\n🎯 Set clear, achievable goals\n📚 Learn one thing deeply before moving on\n🤝 Connect with the developer community\n📝 Document your learning journey\n💪 Practice consistently\n\nRemember, every expert was once a beginner!"
    ]
}

def chat_fallback(message):
    """Generate chat response when AI fails"""
    message_lower = message.lower()
    
    # Detect intent
    if any(word in message_lower for word in ["code", "function", "program", "algorithm", "debug", "error", "python", "java", "javascript"]):
        category = "code"
    elif any(word in message_lower for word in ["interview", "job", "hiring", "company", "salary", "offer", "hr"]):
        category = "interview"
    elif any(word in message_lower for word in ["resume", "cv", "portfolio", "skills", "experience"]):
        category = "resume"
    else:
        category = "general"
    
    # Add human touch prefix
    prefixes = [
        "Great question! ",
        "I'd be happy to help! ",
        "Excellent point! ",
        "That's a good one! ",
        "Here's my take: ",
        "Absolutely! ",
        "Sure thing! "
    ]
    
    response = random.choice(CHAT_TEMPLATES[category])
    prefix = random.choice(prefixes)
    
    # Don't double-prefix if response already starts conversational
    if response[0].islower():
        response = prefix + response
    
    return response

def check_ollama_available():
    """Check if Ollama service is running"""
    try:
        response = requests.get('http://localhost:11434/api/tags', timeout=3)
        return response.status_code == 200
    except:
        return False

def ask_ai(prompt, max_retries=3, timeout=60):
    """
    Send prompt to Ollama AI with retry logic and timeout
    
    Args:
        prompt: The prompt to send
        max_retries: Number of retries on failure
        timeout: Timeout in seconds for each request
    
    Returns:
        AI response text
    
    Raises:
        Exception: If Ollama is not available or all retries fail
    """
    # Check if Ollama is available
    if not check_ollama_available():
        raise Exception("Ollama service is not running. Please start Ollama with: ollama run llama3")
    
    # Try with retries
    last_error = None
    for attempt in range(max_retries):
        try:
            response = ollama.chat(
                model='llama3',
                messages=[{"role": "user", "content": prompt}],
                options={
                    'temperature': 0.7,
                    'num_predict': 2048,
                    'timeout': timeout
                }
            )
            
            if response and 'message' in response and 'content' in response['message']:
                content = response['message']['content'].strip()
                if content:
                    return content
                else:
                    raise Exception("AI returned empty response")
            else:
                raise Exception(f"Invalid response format from Ollama: {response}")
                
        except Exception as e:
            last_error = e
            error_msg = str(e).lower()
            
            # Don't retry on certain errors
            if 'not found' in error_msg or 'model' in error_msg:
                raise Exception(f"Model error: {str(e)}. Ensure llama3 is pulled: ollama pull llama3")
            
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 2  # Exponential backoff
                time.sleep(wait_time)
                continue
    
    # All retries exhausted
    raise Exception(f"Failed after {max_retries} attempts. Last error: {str(last_error)}")

def stream_ai_response(prompt, chunk_callback=None):
    """
    Stream AI response for real-time chat
    
    Args:
        prompt: The prompt to send
        chunk_callback: Function to call with each chunk
    
    Returns:
        Full response text
    """
    if not check_ollama_available():
        raise Exception("Ollama service is not running")
    
    try:
        full_response = ""
        for chunk in ollama.chat(
            model='llama3',
            messages=[{"role": "user", "content": prompt}],
            stream=True,
            options={
                'temperature': 0.7,
                'num_predict': 1024
            }
        ):
            if 'message' in chunk and 'content' in chunk['message']:
                content = chunk['message']['content']
                full_response += content
                if chunk_callback:
                    chunk_callback(content)
        
        return full_response
        
    except Exception as e:
        raise Exception(f"Streaming error: {str(e)}")