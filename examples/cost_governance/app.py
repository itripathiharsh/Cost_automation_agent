import openai

def call_openai():
    # Calling client directly - missing telemetry/event logging!
    response = openai.ChatCompletion.create(
        model="gpt-4",
        messages=[{"role": "user", "content": "How much does a scan cost?"}]
    )
    return response
