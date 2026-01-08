import streamlit as st
import requests
import json
import os
import pickle

# Backend API URL
API_URL = "http://localhost:8000/chatbot"
SESSION_FILE = 'streamlit_session.pkl'

def register_user(username, password):
    """Register a new user"""
    response = requests.post(
        f"{API_URL}/register/",
        json={"username": username, "password": password}
    )
    if response.status_code == 200:
        return response.cookies
    else:
        error_data = response.json()
        raise Exception(error_data.get('error', 'Registration failed'))

def login_user(username, password):
    """Login user and return session cookie"""
    response = requests.post(
        f"{API_URL}/login/",
        json={"username": username, "password": password}
    )
    if response.status_code == 200:
        return response.cookies
    else:
        error_data = response.json()
        raise Exception(error_data.get('error', 'Login failed'))

def get_chats(cookies):
    """Get list of user's chats"""
    response = requests.get(f"{API_URL}/chats/", cookies=cookies)
    if response.status_code == 200:
        return response.json()["chats"]
    return []

def create_new_chat(cookies):
    """Create a new chat session"""
    response = requests.post(f"{API_URL}/chats/new/", cookies=cookies)
    if response.status_code == 200:
        return response.json()
    return None

def get_chat_messages(chat_id, cookies):
    """Get messages for a specific chat"""
    response = requests.get(f"{API_URL}/chats/{chat_id}/", cookies=cookies)
    if response.status_code == 200:
        return response.json()
    return None

def send_message(chat_id, message, cookies):
    """Send a message to the chat"""
    response = requests.post(
        f"{API_URL}/chats/{chat_id}/send/",
        json={"message": message},
        cookies=cookies
    )
    if response.status_code == 200:
        return response.json()
    return None

def delete_user_account(cookies):
    """Delete the user's account"""
    response = requests.post(f"{API_URL}/delete-user/", cookies=cookies)
    if response.status_code == 200:
        return True
    return False

def delete_chat(chat_id, cookies):
    response = requests.post(f"{API_URL}/chats/{chat_id}/delete/", cookies=cookies)
    return response.status_code == 200

def main():
    st.set_page_config(page_title="AI Consultant Chat", layout="wide")
    # Try to load session from file if exists
    if os.path.exists(SESSION_FILE):
        with open(SESSION_FILE, 'rb') as f:
            session_data = pickle.load(f)
            st.session_state.cookies = session_data.get('cookies')
    # Initialize session state
    if "cookies" not in st.session_state:
        st.session_state.cookies = None
    if "current_chat" not in st.session_state:
        st.session_state.current_chat = None
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "show_register" not in st.session_state:
        st.session_state.show_register = False
    if "show_delete_confirmation" not in st.session_state:
        st.session_state.show_delete_confirmation = False
    if "remember_me" not in st.session_state:
        st.session_state.remember_me = False
    # Sidebar for login and chat selection
    with st.sidebar:
        st.title("AI Consultant")
        
        # Login/Register section
        if not st.session_state.cookies:
            if not st.session_state.show_register:
                st.subheader("Login")
                username = st.text_input("Username", key="login_username")
                password = st.text_input("Password", type="password", key="login_password")
                remember_me = st.checkbox("Remember me", key="remember_me")
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Login"):
                        try:
                            cookies = login_user(username, password)
                            if cookies:
                                st.session_state.cookies = cookies
                                if remember_me:
                                    with open(SESSION_FILE, 'wb') as f:
                                        pickle.dump({'cookies': cookies}, f)
                                st.success("Logged in successfully!")
                                st.rerun()
                        except Exception as e:
                            st.error(str(e))
                with col2:
                    if st.button("Register"):
                        st.session_state.show_register = True
                        st.rerun()
            else:
                st.subheader("Register")
                username = st.text_input("Username", key="register_username")
                password = st.text_input("Password", type="password", key="register_password")
                confirm_password = st.text_input("Confirm Password", type="password", key="confirm_password")
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Create Account"):
                        if password != confirm_password:
                            st.error("Passwords do not match!")
                        elif len(password) < 8:
                            st.error("Password must be at least 8 characters long!")
                        else:
                            try:
                                cookies = register_user(username, password)
                                if cookies:
                                    st.session_state.cookies = cookies
                                    st.success("Account created successfully!")
                                    st.session_state.show_register = False
                                    st.rerun()
                            except Exception as e:
                                st.error(str(e))
                with col2:
                    if st.button("Back to Login"):
                        st.session_state.show_register = False
                        st.rerun()
        else:
            # Chat selection
            st.subheader("Your Chats")
            # Refresh chat list if needed
            if st.session_state.get('chats_refresh', False):
                st.session_state.chats_refresh = False
            chats = get_chats(st.session_state.cookies)
            chats = sorted(chats, key=lambda c: c.get('created_at', ''), reverse=True)
            if st.button("New Chat"):
                # Check for existing empty chat
                empty_chat = next((c for c in chats if c.get('title') == 'New Chat'), None)
                if empty_chat:
                    st.session_state.current_chat = empty_chat["id"]
                    chat_data = get_chat_messages(empty_chat["id"], st.session_state.cookies)
                    if chat_data:
                        st.session_state.messages = chat_data["messages"]
                    st.session_state.is_new_chat = True
                    st.rerun()
                else:
                    new_chat = create_new_chat(st.session_state.cookies)
                    if new_chat:
                        st.session_state.current_chat = new_chat["id"]
                        st.session_state.messages = []
                        st.session_state.is_new_chat = True
                        st.rerun()
                    else:
                        st.error("Failed to create a new chat. Please check your connection and try again.")
            # Show chat titles (first query or placeholder)
            for chat in chats:
                title = chat.get('title') or "Untitled Chat"
                col1, col2 = st.columns([8, 1])
                with col1:
                    if st.button(title, key=f"chat_{chat['id']}"):
                        st.session_state.current_chat = chat["id"]
                        chat_data = get_chat_messages(chat["id"], st.session_state.cookies)
                        if chat_data:
                            st.session_state.messages = chat_data["messages"]
                        st.session_state.is_new_chat = False
                        st.rerun()
                with col2:
                    if st.button("🗑️", key=f"delete_{chat['id']}"):
                        st.session_state.chat_to_delete = chat["id"]
                        st.session_state.show_delete_confirmation = True
                        st.rerun()
            # Confirmation dialog
            if st.session_state.get("show_delete_confirmation", False):
                chat_id = st.session_state.get("chat_to_delete")
                if chat_id:
                    st.warning("Do you want to delete the chat?")
                    col_yes, col_no = st.columns(2)
                    with col_yes:
                        if st.button("Yes", key="confirm_delete_yes"):
                            if delete_chat(chat_id, st.session_state.cookies):
                                st.success("Chat deleted.")
                                st.session_state.show_delete_confirmation = False
                                st.session_state.chat_to_delete = None
                                if st.session_state.current_chat == chat_id:
                                    st.session_state.current_chat = None
                                    st.session_state.messages = []
                                st.session_state.chats_refresh = True
                            else:
                                st.error("Failed to delete chat.")
                            st.session_state.show_delete_confirmation = False
                            st.session_state.chat_to_delete = None
                            st.rerun()
                    with col_no:
                        if st.button("No", key="confirm_delete_no"):
                            st.session_state.show_delete_confirmation = False
                            st.session_state.chat_to_delete = None
                            st.rerun()
            st.divider()
            
            # Account management section
            st.subheader("Account")
            if st.button("Logout"):
                st.session_state.cookies = None
                st.session_state.current_chat = None
                st.session_state.messages = []
                st.session_state.is_new_chat = False
                st.session_state.remember_me = False
                if os.path.exists(SESSION_FILE):
                    os.remove(SESSION_FILE)
                st.rerun()

    # Main chat interface
    if st.session_state.cookies:
        if not st.session_state.current_chat:
            st.info("Select a chat from the sidebar or create a new one!")
        else:
            # Fetch messages for the current chat if not already loaded
            if not st.session_state.get('messages'):
                chat_data = get_chat_messages(st.session_state.current_chat, st.session_state.cookies)
                if chat_data:
                    st.session_state.messages = chat_data["messages"]
            # Check if current chat is empty (no user messages)
            is_empty_chat = not any(m["is_user"] for m in st.session_state.messages)
            if getattr(st.session_state, 'is_new_chat', False) and is_empty_chat:
                st.markdown("<h2 style='text-align: center;'>Enter your query below:</h2>", unsafe_allow_html=True)
                prompt = st.chat_input("Type your message here...")
                if prompt:
                    st.chat_message("user").write(prompt)
                    response = send_message(st.session_state.current_chat, prompt, st.session_state.cookies)
                    if response:
                        st.chat_message("assistant").write(response["bot_response"]["content"])
                        st.session_state.messages.extend([
                            response["user_message"],
                            response["bot_response"]
                        ])
                        st.session_state.is_new_chat = False
                        # Rerun to update sidebar title
                        st.rerun()
            else:
                for message in st.session_state.messages:
                    if message["is_user"]:
                        st.chat_message("user").write(message["content"])
                    else:
                        st.chat_message("assistant").write(message["content"])
                prompt = st.chat_input("Type your message here...")
                if prompt:
                    st.chat_message("user").write(prompt)
                    response = send_message(st.session_state.current_chat, prompt, st.session_state.cookies)
                    if response:
                        st.chat_message("assistant").write(response["bot_response"]["content"])
                        st.session_state.messages.extend([
                            response["user_message"],
                            response["bot_response"]
                        ])
                        # Rerun to update sidebar title if first user message
                        if len([m for m in st.session_state.messages if m["is_user"]]) == 1:
                            st.rerun()
    else:
        st.info("Please login or register to start chatting!")

if __name__ == "__main__":
    main() 