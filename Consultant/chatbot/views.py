from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from django.views.decorators.http import require_POST
from django.conf import settings
from .models import Chat, Message
import json
import sys
import os
import google.generativeai as genai

# Add the parent directory to the path to import from embed_papers
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from embed_papers import classify_query

# Create your views here.

@csrf_exempt
def register(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            
            if not username or not password:
                return JsonResponse({'error': 'Username and password are required'}, status=400)
            
            # Check if user exists
            if User.objects.filter(username=username).exists():
                return JsonResponse({'error': 'Username already exists'}, status=400)
            
            # Create user
            user = User.objects.create_user(username=username, password=password)
            login(request, user)
            
            return JsonResponse({
                'message': 'User registered successfully',
                'user_id': user.id,
                'username': user.username
            })
        except Exception as e:
            return JsonResponse({'error': f'Registration failed: {str(e)}'}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@csrf_exempt
def login_view(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')
            
            if not username or not password:
                return JsonResponse({'error': 'Username and password are required'}, status=400)
            
            # Try to authenticate
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                login(request, user)
                return JsonResponse({
                    'message': 'Login successful',
                    'user_id': user.id,
                    'username': user.username
                })
            else:
                # Check if user exists
                if User.objects.filter(username=username).exists():
                    return JsonResponse({'error': 'Invalid password'}, status=401)
                else:
                    return JsonResponse({'error': 'User does not exist'}, status=401)
        except Exception as e:
            return JsonResponse({'error': f'Login failed: {str(e)}'}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@login_required
def chat_list(request):
    chats = Chat.objects.filter(user=request.user).order_by('-updated_at')
    chat_list = [{
        'id': chat.id,
        'title': chat.title,
        'created_at': chat.created_at.isoformat(),
        'updated_at': chat.updated_at.isoformat()
    } for chat in chats]
    return JsonResponse({'chats': chat_list})

@login_required
def chat_detail(request, chat_id):
    try:
        chat = Chat.objects.get(id=chat_id, user=request.user)
        messages = chat.messages.all().order_by('timestamp')
        message_list = [{
            'id': msg.id,
            'content': msg.content,
            'is_user': msg.is_user,
            'timestamp': msg.timestamp.isoformat()
        } for msg in messages]
        return JsonResponse({
            'chat': {
                'id': chat.id,
                'title': chat.title,
                'created_at': chat.created_at.isoformat()
            },
            'messages': message_list
        })
    except Chat.DoesNotExist:
        return JsonResponse({'error': 'Chat not found'}, status=404)

@login_required
@csrf_exempt
def new_chat(request):
    chat = Chat.objects.create(user=request.user)
    return JsonResponse({
        'id': chat.id,
        'title': chat.title,
        'created_at': chat.created_at.isoformat()
    })

@login_required
@csrf_exempt
def send_message(request, chat_id):
    if request.method == 'POST':
        try:
            chat = Chat.objects.get(id=chat_id, user=request.user)
            data = json.loads(request.body)
            message_content = data.get('message', '')
            
            if not message_content:
                return JsonResponse({'error': 'Message content is required'}, status=400)
            
            # Save user message
            user_message = Message.objects.create(
                chat=chat,
                content=message_content,
                is_user=True
            )
            
            # If this is the first user message, update the chat title
            if chat.title == "New Chat":
                chat.title = message_content[:200]  # Limit to 200 chars (DB limit)
                chat.save()

            # --- Begin: Query chunking, embedding, and similarity search with scores ---
            try:
                from langchain.text_splitter import RecursiveCharacterTextSplitter
                from langchain_community.embeddings import HuggingFaceEmbeddings
                from langchain_community.vectorstores import FAISS

                faiss_index_path = "faiss_papers_index"
                embeddings = HuggingFaceEmbeddings(model_name="BAAI/bge-base-en-v1.5")
                vectorstore = FAISS.load_local(faiss_index_path, embeddings, allow_dangerous_deserialization=True)

                is_summarization_request = message_content.lower().startswith("summarize")

                if is_summarization_request:
                    # Extract the paper title from the query
                    target_title_query = message_content[len("summarize"):].strip()

                    # Retrieve all chunks from the matching paper (case-insensitive)
                    all_chunks = vectorstore.docstore._dict.values()
                    target_chunks = [
                        chunk.page_content for chunk in all_chunks
                        if chunk.metadata.get('title', '').lower() == target_title_query.lower()
                    ]
                    top_chunks = target_chunks
                else:
                    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
                    query_chunks = splitter.split_text(message_content)

                    # Classify the user query
                    query_classification = classify_query(message_content)

                    all_results = []
                    for i, chunk in enumerate(query_chunks):
                        # Get more results for hybrid filtering
                        results = vectorstore.similarity_search_with_score(chunk, k=20)
                        for res, score in results:
                            all_results.append({
                                'res': res,
                                'score': score,
                                'query_chunk_index': i,
                                'source': res.metadata.get('source', 'N/A'),
                                'domain': res.metadata.get('domain', 'general'),
                                'region': res.metadata.get('region', 'global'),
                                'intent': res.metadata.get('intent', 'general'),
                                'title': res.metadata.get('title', 'N/A')
                            })

                    # Hybrid search: Combine semantic similarity with metadata filtering
                    filtered_results = []
                    for item in all_results:
                        # Semantic similarity score (lower is better)
                        semantic_score = item['score']
                        
                        # Metadata matching bonus (reduce score for better matches)
                        domain_match = 1.0 if item['domain'] == query_classification['domain'] else 0.0
                        region_match = 1.0 if item['region'] == query_classification['region'] else 0.0
                        intent_match = 1.0 if item['intent'] == query_classification['intent'] else 0.0
                        
                        # Calculate hybrid score (lower is better)
                        metadata_bonus = (domain_match + region_match + intent_match) * 0.1  # Small bonus for metadata matches
                        hybrid_score = semantic_score - metadata_bonus
                        
                        item['hybrid_score'] = hybrid_score
                        filtered_results.append(item)

                    # Sort by hybrid score (lower is better)
                    filtered_results.sort(key=lambda x: x['hybrid_score'])

                    top_k = 10
                    # Apply relevance threshold - only keep chunks with good similarity scores
                    relevance_threshold = 0.8
                    relevant_chunks = []
                    
                    for item in filtered_results[:top_k]:
                        # Convert similarity score to relevance score (lower distance = higher relevance)
                        relevance_score = 1.0 - item['hybrid_score']
                        
                        # Only include chunks that meet the high relevance threshold
                        if relevance_score >= relevance_threshold:
                            relevant_chunks.append(item['res'].page_content)
                    
                    top_chunks = relevant_chunks
            except Exception as e:
                top_chunks = []
            # --- End: Query chunking, embedding, and similarity search with scores ---

            # --- Begin: Gemini 1.5 Flash API Integration ---
            def call_gemini_api(context, retrieved_chunks, user_query, is_summarization_request):
                genai.configure(api_key=settings.GEMINI_API_KEY)
                model = genai.GenerativeModel(model_name="gemini-1.5-flash")
                
                # Extract the main topic from the query for the error message
                query_topic = user_query.strip()
                if len(query_topic) > 50:
                    query_topic = query_topic[:50] + "..."
                
                # Compose the prompt with enhanced instruction
                if is_summarization_request:
                    context_text = f"Summarize the following research paper based on the provided text excerpts:\n\n{user_query}\n\n"
                else:
                    context_text = f"""You are a research assistant with access to academic research papers. Your task is to provide comprehensive, detailed answers based on the provided research paper excerpts.

IMPORTANT INSTRUCTIONS:
1. Use the provided research paper excerpts to give detailed, specific answers
2. Include relevant findings, methodologies, and conclusions from the research
3. Provide comprehensive explanations with specific details from the papers
4. Cite specific information from the excerpts when possible
5. Structure your answer logically with clear sections if appropriate
6. If multiple papers provide different perspectives, include all relevant viewpoints

If no research paper excerpts are provided OR if the provided excerpts do not contain sufficient information to answer the query, respond with this exact message:
"I do not have information about {query_topic}. Please provide relevant research papers so that I can provide accurate answers."

Base your answer entirely on the provided research paper excerpts. Provide detailed, academic-level responses that demonstrate deep understanding of the research content.\n\n"""
                
                if retrieved_chunks:
                    context_text += "Relevant research paper excerpts:\n"
                    for idx, chunk_text in enumerate(retrieved_chunks):
                        context_text += f"[{idx+1}] {chunk_text}\n"
                    context_text += "\n"
                else:
                    context_text += "No relevant research paper excerpts found.\n\n"
                
                if context:
                    context_text += "Previous conversation:\n"
                    for msg in context:
                        role = 'User' if msg['is_user'] else 'Assistant'
                        context_text += f"{role}: {msg['content']}\n"
                    context_text += "\n"
                
                context_text += f"User: {user_query}\nAssistant:"
                response = model.generate_content(context_text)
                return response.text
            
            # Gather previous messages for context (user and assistant)
            prev_msgs = list(Message.objects.filter(chat=chat).order_by('timestamp').values('is_user', 'content'))
            
            # Call Gemini API with context, top chunks, and user query
            gemini_response = call_gemini_api(prev_msgs, top_chunks, message_content, is_summarization_request)
            
            # Save Gemini response as assistant message
            bot_response = Message.objects.create(
                chat=chat,
                content=gemini_response,
                is_user=False
            )
            # --- End: Gemini 1.5 Flash API Integration ---

            return JsonResponse({
                'user_message': {
                    'id': user_message.id,
                    'content': user_message.content,
                    'timestamp': user_message.timestamp.isoformat(),
                    'is_user': True
                },
                'bot_response': {
                    'id': bot_response.id,
                    'content': bot_response.content,
                    'timestamp': bot_response.timestamp.isoformat(),
                    'is_user': False
                }
            })
        except Chat.DoesNotExist:
            return JsonResponse({'error': 'Chat not found'}, status=404)
    
    return JsonResponse({'error': 'Invalid request method'}, status=400)

@login_required
@csrf_exempt
@require_POST
def delete_chat(request, chat_id):
    try:
        chat = Chat.objects.get(id=chat_id, user=request.user)
        chat.delete()
        return JsonResponse({'success': True})
    except Chat.DoesNotExist:
        return JsonResponse({'error': 'Chat not found'}, status=404)
