from Map.app.core.config import Settings


def create_chat_model(settings: Settings):
    """Create the configured LangChain Groq model on demand.

    Importing the application does not require LangChain/Groq to be installed;
    the deterministic search planner remains available without those extras.
    """
    api_key = settings.groq_api_key
    if api_key is None or not api_key.get_secret_value():
        raise RuntimeError("GROQ_API_KEY is not configured")

    try:
        from langchain_groq import ChatGroq
    except ImportError as error:
        raise RuntimeError("Optional LangChain/Groq dependencies are not installed") from error

    return ChatGroq(
        model=settings.groq_model,
        temperature=settings.groq_temperature,
        api_key=api_key.get_secret_value(),
        timeout=settings.groq_timeout_seconds,
        max_retries=settings.groq_max_retries,
    )
