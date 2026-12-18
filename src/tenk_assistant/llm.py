import os
import sys

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel


def get_model() -> BaseChatModel:
    """Read the setting and prepare the AI model"""
    load_dotenv()
    model_name = os.environ["LLM_MODEL"]
    model = init_chat_model(model_name)
    return model


def ask(prompt: str) -> str:
    """Send the prompt to the model and return the answer text"""
    model = get_model()
    message = model.invoke(prompt)
    return message.text


if __name__ == "__main__":
    print(ask(sys.argv[1]))
