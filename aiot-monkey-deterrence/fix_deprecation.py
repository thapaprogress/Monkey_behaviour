# Fix deprecation warning
with open('aiot-monkey-deterrence/app/streamlit_app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the deprecated parameter
content = content.replace("use_column_width=True", "width='stretch'")

with open('aiot-monkey-deterrence/app/streamlit_app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Fixed deprecation warning")
