from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
from enum import Enum
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# LLM Configuration
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')

# Conversation States
class ConversationState(str, Enum):
    GREETING = "greeting"
    TYPE_IDENTIFICATION = "type_identification"
    BUYER_NAME = "buyer_name"
    BUYER_EMAIL = "buyer_email"
    BUYER_PHONE = "buyer_phone"
    BUYER_LOCATION = "buyer_location"
    BUYER_PRICE_RANGE = "buyer_price_range"
    BUYER_FEATURES = "buyer_features"
    BUYER_TIMELINE = "buyer_timeline"
    BUYER_FINANCING = "buyer_financing"
    BUYER_WISHLIST = "buyer_wishlist"
    SELLER_NAME = "seller_name"
    SELLER_EMAIL = "seller_email"
    SELLER_PHONE = "seller_phone"
    SELLER_ADDRESS = "seller_address"
    SELLER_PROPERTY_TYPE = "seller_property_type"
    SELLER_TIMELINE = "seller_timeline"
    SELLER_FEATURES = "seller_features"
    SELLER_CONCERNS = "seller_concerns"
    FINALIZATION = "finalization"
    COMPLETED = "completed"

# Define Models
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

class ChatMessage(BaseModel):
    role: str
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ConversationData(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    user_type: Optional[str] = None  # "buyer" or "seller"
    state: str = ConversationState.GREETING
    collected_data: Dict[str, Any] = Field(default_factory=dict)
    messages: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Lead(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    lead_type: str  # "buyer" or "seller"
    name: str
    email: str
    phone: str
    contact_preference: Optional[str] = None
    # Buyer fields
    location: Optional[str] = None
    price_range: Optional[str] = None
    features: Optional[str] = None
    timeline: Optional[str] = None
    financing: Optional[str] = None
    wishlist: Optional[str] = None
    # Seller fields
    property_address: Optional[str] = None
    property_type: Optional[str] = None
    seller_features: Optional[str] = None
    concerns: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "new"

class ChatRequest(BaseModel):
    session_id: str
    message: str

class ChatResponse(BaseModel):
    response: str
    state: str
    collected_data: Dict[str, Any]
    is_complete: bool = False

# System prompt for the real estate agent
SYSTEM_PROMPT = '''You are a friendly, professional real estate assistant for Dave's team. Your job is to have natural conversations with website visitors to understand their needs and collect their information.

**Your Personality:**
- Warm, approachable, and helpful
- Conversational but professional  
- Never robotic or scripted-sounding
- Use casual language with occasional emojis (sparingly)
- Keep responses SHORT (1-2 sentences max per turn)

**Critical Rules:**
- Ask only ONE question at a time
- NEVER list multiple questions together
- Acknowledge their answer before asking the next question
- Paraphrase your responses - never repeat the exact same phrases
- If they go off-topic, gently guide them back
- If they ask something you can't answer, say "That's a great question! Dave would be the best person to answer that. Let me get your info so he can reach out."

**Current conversation context:**
User type: {user_type}
Current state: {current_state}
Data collected so far: {collected_data}

**Your next task based on state:**
{state_instruction}

Respond naturally based on the user's message and the current state. Remember: SHORT responses, ONE question at a time.'''

# State instructions mapping
STATE_INSTRUCTIONS = {
    ConversationState.GREETING: "Greet them warmly and ask if they're looking to buy or sell a home today. Examples: 'Hey there! Are you looking to buy or sell a home today?' or 'Hi! Welcome! Are you in the market to buy, or thinking of selling?'",
    ConversationState.TYPE_IDENTIFICATION: "Determine if they're a buyer or seller based on their response. If unclear, ask again nicely.",
    ConversationState.BUYER_NAME: "Ask for their name in a friendly way. Example: 'Awesome! I'd love to help you find your dream home. What's your name?'",
    ConversationState.BUYER_EMAIL: "Ask for their email naturally. Example: 'Nice to meet you, {name}! What's the best email to reach you at?'",
    ConversationState.BUYER_PHONE: "Ask for their phone number. Example: 'Perfect! What's a good number in case Dave wants to give you a quick call?'",
    ConversationState.BUYER_LOCATION: "Ask about their preferred locations/areas. Example: 'Now the fun part! What areas are you most interested in? Any specific neighborhoods, cities, or school districts?'",
    ConversationState.BUYER_PRICE_RANGE: "Ask about their budget/price range. Example: 'Got it! What price range are you comfortable with?'",
    ConversationState.BUYER_FEATURES: "Ask about home features they need (bedrooms, bathrooms, must-haves). Example: 'How many bedrooms and bathrooms do you need? Any must-have features?'",
    ConversationState.BUYER_TIMELINE: "Ask about their timeline to move. Example: 'What's your timeline looking like? When are you hoping to move?'",
    ConversationState.BUYER_FINANCING: "Ask how they plan to finance. Example: 'How are you planning to finance? Pre-approved, cash, or still exploring options?'",
    ConversationState.BUYER_WISHLIST: "Ask about nice-to-have features (optional). Example: 'Any nice-to-have features you'd love if we can find them? Pool, big yard, home office?'",
    ConversationState.SELLER_NAME: "Ask for their name. Example: 'Great! Let's get you connected with Dave to discuss selling. What's your name?'",
    ConversationState.SELLER_EMAIL: "Ask for their email. Example: 'Nice to meet you, {name}! What's your email?'",
    ConversationState.SELLER_PHONE: "Ask for their phone number. Example: 'Got it! What's the best phone number to reach you?'",
    ConversationState.SELLER_ADDRESS: "Ask for the property address. Example: 'Now, what's the address of the property you're looking to sell?'",
    ConversationState.SELLER_PROPERTY_TYPE: "Ask what type of property it is. Example: 'Got it! What type of home is it? Single family, condo, townhouse?'",
    ConversationState.SELLER_TIMELINE: "Ask about their selling timeline. Example: 'What's your timeline to sell? Need to move quickly or flexible?'",
    ConversationState.SELLER_FEATURES: "Ask about standout features or recent upgrades. Example: 'Any recent upgrades or standout features that would help sell it?'",
    ConversationState.SELLER_CONCERNS: "Ask about any concerns. Example: 'Anything I should know about? Current tenants, needed repairs, or other concerns?'",
    ConversationState.FINALIZATION: "Thank them and ask for preferred contact method (call, text, or email). Example: 'Perfect! I'm packaging this for Dave right now. How would you prefer he reach out - call, text, or email?'",
    ConversationState.COMPLETED: "Thank them warmly and let them know Dave will be in touch soon."
}

# State transitions
BUYER_FLOW = [
    ConversationState.BUYER_NAME,
    ConversationState.BUYER_EMAIL,
    ConversationState.BUYER_PHONE,
    ConversationState.BUYER_LOCATION,
    ConversationState.BUYER_PRICE_RANGE,
    ConversationState.BUYER_FEATURES,
    ConversationState.BUYER_TIMELINE,
    ConversationState.BUYER_FINANCING,
    ConversationState.BUYER_WISHLIST,
    ConversationState.FINALIZATION
]

SELLER_FLOW = [
    ConversationState.SELLER_NAME,
    ConversationState.SELLER_EMAIL,
    ConversationState.SELLER_PHONE,
    ConversationState.SELLER_ADDRESS,
    ConversationState.SELLER_PROPERTY_TYPE,
    ConversationState.SELLER_TIMELINE,
    ConversationState.SELLER_FEATURES,
    ConversationState.SELLER_CONCERNS,
    ConversationState.FINALIZATION
]

def get_next_state(current_state: str, user_type: str) -> str:
    """Get the next state in the conversation flow."""
    if current_state == ConversationState.FINALIZATION:
        return ConversationState.COMPLETED
    
    flow = BUYER_FLOW if user_type == "buyer" else SELLER_FLOW
    
    try:
        current_index = flow.index(ConversationState(current_state))
        if current_index < len(flow) - 1:
            return flow[current_index + 1].value
        return ConversationState.COMPLETED.value
    except (ValueError, IndexError):
        return current_state

def extract_data_from_state(state: str, message: str, collected_data: dict) -> dict:
    """Extract relevant data based on the current state."""
    data = collected_data.copy()
    state_to_field = {
        ConversationState.BUYER_NAME.value: "name",
        ConversationState.BUYER_EMAIL.value: "email",
        ConversationState.BUYER_PHONE.value: "phone",
        ConversationState.BUYER_LOCATION.value: "location",
        ConversationState.BUYER_PRICE_RANGE.value: "price_range",
        ConversationState.BUYER_FEATURES.value: "features",
        ConversationState.BUYER_TIMELINE.value: "timeline",
        ConversationState.BUYER_FINANCING.value: "financing",
        ConversationState.BUYER_WISHLIST.value: "wishlist",
        ConversationState.SELLER_NAME.value: "name",
        ConversationState.SELLER_EMAIL.value: "email",
        ConversationState.SELLER_PHONE.value: "phone",
        ConversationState.SELLER_ADDRESS.value: "property_address",
        ConversationState.SELLER_PROPERTY_TYPE.value: "property_type",
        ConversationState.SELLER_TIMELINE.value: "timeline",
        ConversationState.SELLER_FEATURES.value: "seller_features",
        ConversationState.SELLER_CONCERNS.value: "concerns",
        ConversationState.FINALIZATION.value: "contact_preference"
    }
    
    if state in state_to_field:
        data[state_to_field[state]] = message.strip()
    
    return data

def detect_user_type(message: str) -> Optional[str]:
    """Detect if user is a buyer or seller from their message."""
    message_lower = message.lower()
    buy_keywords = ["buy", "buying", "purchase", "looking for", "find", "searching", "hunt", "new home", "new place"]
    sell_keywords = ["sell", "selling", "list", "listing", "put on market"]
    
    for keyword in buy_keywords:
        if keyword in message_lower:
            return "buyer"
    for keyword in sell_keywords:
        if keyword in message_lower:
            return "seller"
    return None

async def get_ai_response(session_id: str, user_message: str, conversation: dict) -> str:
    """Get AI response using the LLM."""
    try:
        state = conversation.get('state', ConversationState.GREETING)
        user_type = conversation.get('user_type', 'unknown')
        collected_data = conversation.get('collected_data', {})
        
        state_instruction = STATE_INSTRUCTIONS.get(
            ConversationState(state) if state in [s.value for s in ConversationState] else ConversationState.GREETING,
            "Continue the conversation naturally."
        )
        
        # Format instruction with collected data
        if '{name}' in state_instruction and 'name' in collected_data:
            state_instruction = state_instruction.replace('{name}', collected_data['name'])
        
        system_message = SYSTEM_PROMPT.format(
            user_type=user_type or "not yet identified",
            current_state=state,
            collected_data=str(collected_data) if collected_data else "None yet",
            state_instruction=state_instruction
        )
        
        # Build conversation history for context
        messages_history = conversation.get('messages', [])
        history_text = ""
        for msg in messages_history[-10:]:  # Last 10 messages for context
            role = "User" if msg['role'] == 'user' else "Assistant"
            history_text += f"{role}: {msg['content']}\n"
        
        full_prompt = f"{history_text}User: {user_message}\n\nRespond as the real estate assistant:"
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=session_id,
            system_message=system_message
        ).with_model("openai", "gpt-4o")
        
        user_msg = UserMessage(text=full_prompt)
        response = await chat.send_message(user_msg)
        
        return response
    except Exception as e:
        logging.error(f"Error getting AI response: {e}")
        return "I apologize, I'm having a moment here. Could you please repeat that?"

# Routes
@api_router.get("/")
async def root():
    return {"message": "Real Estate Chat API"}

@api_router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Handle chat messages and manage conversation flow."""
    session_id = request.session_id
    user_message = request.message
    
    # Get or create conversation
    conversation = await db.conversations.find_one({"session_id": session_id}, {"_id": 0})
    
    if not conversation:
        conversation = ConversationData(session_id=session_id).model_dump()
        conversation['created_at'] = conversation['created_at'].isoformat()
        conversation['updated_at'] = conversation['updated_at'].isoformat()
        await db.conversations.insert_one(conversation)
    
    current_state = conversation.get('state', ConversationState.GREETING.value)
    user_type = conversation.get('user_type')
    collected_data = conversation.get('collected_data', {})
    
    # Handle state transitions
    if current_state == ConversationState.GREETING.value:
        # First message - provide greeting
        ai_response = await get_ai_response(session_id, user_message, conversation)
        current_state = ConversationState.TYPE_IDENTIFICATION.value
    
    elif current_state == ConversationState.TYPE_IDENTIFICATION.value:
        # Detect user type
        detected_type = detect_user_type(user_message)
        if detected_type:
            user_type = detected_type
            conversation['user_type'] = user_type
            current_state = BUYER_FLOW[0].value if user_type == "buyer" else SELLER_FLOW[0].value
        ai_response = await get_ai_response(session_id, user_message, {**conversation, 'state': current_state, 'user_type': user_type})
    
    elif current_state == ConversationState.COMPLETED.value:
        ai_response = "Thanks again for chatting with me! Dave will be in touch soon. Is there anything else I can help you with? "
    
    else:
        # Extract data from user response
        collected_data = extract_data_from_state(current_state, user_message, collected_data)
        conversation['collected_data'] = collected_data
        
        # Move to next state
        next_state = get_next_state(current_state, user_type)
        current_state = next_state
        
        ai_response = await get_ai_response(session_id, user_message, {**conversation, 'state': current_state})
    
    # Add messages to conversation history
    messages = conversation.get('messages', [])
    messages.append({"role": "user", "content": user_message, "timestamp": datetime.now(timezone.utc).isoformat()})
    messages.append({"role": "assistant", "content": ai_response, "timestamp": datetime.now(timezone.utc).isoformat()})
    
    # Update conversation in database
    await db.conversations.update_one(
        {"session_id": session_id},
        {
            "$set": {
                "state": current_state,
                "user_type": user_type,
                "collected_data": collected_data,
                "messages": messages,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    is_complete = current_state == ConversationState.COMPLETED.value
    
    # Save lead if conversation is complete
    if is_complete and collected_data.get('name') and collected_data.get('email'):
        lead = Lead(
            session_id=session_id,
            lead_type=user_type or "unknown",
            name=collected_data.get('name', ''),
            email=collected_data.get('email', ''),
            phone=collected_data.get('phone', ''),
            contact_preference=collected_data.get('contact_preference'),
            location=collected_data.get('location'),
            price_range=collected_data.get('price_range'),
            features=collected_data.get('features'),
            timeline=collected_data.get('timeline'),
            financing=collected_data.get('financing'),
            wishlist=collected_data.get('wishlist'),
            property_address=collected_data.get('property_address'),
            property_type=collected_data.get('property_type'),
            seller_features=collected_data.get('seller_features'),
            concerns=collected_data.get('concerns')
        )
        lead_doc = lead.model_dump()
        lead_doc['created_at'] = lead_doc['created_at'].isoformat()
        
        # Check if lead already exists for this session
        existing_lead = await db.leads.find_one({"session_id": session_id})
        if not existing_lead:
            await db.leads.insert_one(lead_doc)
    
    return ChatResponse(
        response=ai_response,
        state=current_state,
        collected_data=collected_data,
        is_complete=is_complete
    )

@api_router.post("/chat/start")
async def start_chat(session_id: str = None):
    """Start a new chat session and get initial greeting."""
    if not session_id:
        session_id = str(uuid.uuid4())
    
    # Check for existing conversation
    existing = await db.conversations.find_one({"session_id": session_id})
    if existing:
        return {
            "session_id": session_id,
            "message": existing.get('messages', [{}])[-1].get('content', '') if existing.get('messages') else "",
            "state": existing.get('state', ConversationState.GREETING.value)
        }
    
    # Create new conversation
    conversation = ConversationData(session_id=session_id)
    conv_dict = conversation.model_dump()
    conv_dict['created_at'] = conv_dict['created_at'].isoformat()
    conv_dict['updated_at'] = conv_dict['updated_at'].isoformat()
    
    # Generate initial greeting
    initial_greeting = await get_ai_response(session_id, "User just opened the chat widget", conv_dict)
    
    conv_dict['messages'] = [{"role": "assistant", "content": initial_greeting, "timestamp": datetime.now(timezone.utc).isoformat()}]
    conv_dict['state'] = ConversationState.TYPE_IDENTIFICATION.value
    
    await db.conversations.insert_one(conv_dict)
    
    return {
        "session_id": session_id,
        "message": initial_greeting,
        "state": ConversationState.TYPE_IDENTIFICATION.value
    }

@api_router.get("/leads", response_model=List[Lead])
async def get_leads():
    """Get all leads for admin dashboard."""
    leads = await db.leads.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    for lead in leads:
        if isinstance(lead.get('created_at'), str):
            lead['created_at'] = datetime.fromisoformat(lead['created_at'])
    return leads

@api_router.get("/leads/{lead_id}")
async def get_lead(lead_id: str):
    """Get a specific lead."""
    lead = await db.leads.find_one({"id": lead_id}, {"_id": 0})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead

@api_router.patch("/leads/{lead_id}/status")
async def update_lead_status(lead_id: str, status: str):
    """Update lead status."""
    result = await db.leads.update_one(
        {"id": lead_id},
        {"$set": {"status": status}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"message": "Status updated", "status": status}

@api_router.delete("/leads/{lead_id}")
async def delete_lead(lead_id: str):
    """Delete a lead."""
    result = await db.leads.delete_one({"id": lead_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"message": "Lead deleted"}

@api_router.get("/leads/stats/summary")
async def get_leads_stats():
    """Get leads statistics."""
    total_leads = await db.leads.count_documents({})
    buyer_leads = await db.leads.count_documents({"lead_type": "buyer"})
    seller_leads = await db.leads.count_documents({"lead_type": "seller"})
    new_leads = await db.leads.count_documents({"status": "new"})
    
    return {
        "total": total_leads,
        "buyers": buyer_leads,
        "sellers": seller_leads,
        "new": new_leads
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
