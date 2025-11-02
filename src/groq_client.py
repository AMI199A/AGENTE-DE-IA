from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))



#MARLON ESTUARDO CHEN CACAO 0902-23-5365