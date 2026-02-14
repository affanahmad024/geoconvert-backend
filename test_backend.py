import requests
import os

BASE_URL = "http://localhost:8000/api/v1"

def test_flow():
    # 1. Register
    email = f"test_{os.urandom(4).hex()}@example.com"
    password = "password123"
    print(f"Registering user: {email}")
    
    try:
        r = requests.post(f"{BASE_URL}/users/", json={
            "email": email,
            "password": password,
            "full_name": "Test User"
        })
        if r.status_code == 200:
            print("Registration successful")
        else:
            print(f"Registration failed: {r.text}")
            return
    except Exception as e:
        print(f"Connection failed: {e}")
        print("Ensure the backend is running: `uvicorn app.main:app --reload`")
        return

    # 2. Login
    print("Logging in...")
    r = requests.post(f"{BASE_URL}/auth/login", data={
        "username": email,
        "password": password
    })
    if r.status_code != 200:
        print(f"Login failed: {r.text}")
        return
    token = r.json()["access_token"]
    print("Login successful, token received")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # 3. Upload File
    # Create dummy csv
    with open("test.csv", "w") as f:
        f.write("id,Latitude,Longitude\n1,51.5074,-0.1278\n2,48.8566,2.3522")
        
    print("Uploading file...")
    with open("test.csv", "rb") as f:
        r = requests.post(
            f"{BASE_URL}/convert/upload?source_crs=4326&target_crs=3857",
            headers=headers,
            files={"file": f}
        )
    
    if r.status_code != 200:
        print(f"Upload failed: {r.text}")
        return
    
    job = r.json()
    print(f"Upload successful. Job ID: {job['id']}, Status: {job['status']}")
    
    # 4. Check Download (if completed)
    if job["status"] == "completed":
        print("Downloading result...")
        r = requests.get(f"{BASE_URL}/convert/{job['id']}/download", headers=headers)
        if r.status_code == 200:
            print("Download successful")
            # print(r.text)
        else:
            print(f"Download failed: {r.text}")

if __name__ == "__main__":
    test_flow()
