import webbrowser
import time

url = "http://localhost:18080"
print(f"Opening browser to: {url}")
webbrowser.open(url)
time.sleep(2)
print("Browser opened successfully!")
