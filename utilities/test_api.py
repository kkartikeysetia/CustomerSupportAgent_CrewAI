from openai import OpenAI

client = OpenAI(
    api_key="euri-caed51b2f327ff316fa0b2ede2eafce52fd6e974cfd052b39e72b1ea49f7c67e",
    base_url="https://api.customer.one/api/v1/euri"
)

response = client.chat.completions.create(
    model="gpt-4.1-nano",
    messages=[
        {"role": "user", "content": "Hello"}
    ]
)

print(response.choices[0].message.content)