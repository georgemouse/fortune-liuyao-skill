"""One-time OAuth on the owner's computer; sends tokens directly to GitHub Secrets."""
import argparse
import http.server
import json
from pathlib import Path
import secrets
import subprocess
import urllib.parse
import urllib.request
import webbrowser

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--client-json",required=True,type=Path)
    p.add_argument("--repository",default="georgemouse/fortune-liuyao-skill")
    a=p.parse_args()
    client=json.loads(a.client_json.read_text())["installed"]
    state=secrets.token_urlsafe(32)
    response={}
    class Callback(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            values=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if values.get("state")!=[state]:
                self.send_error(400);return
            response.update(values)
            self.send_response(200);self.end_headers()
            self.wfile.write(b"Authorization received. Return to your terminal.")
        def log_message(self,*args):pass
    server=http.server.HTTPServer(("127.0.0.1",0),Callback)
    redirect=f"http://127.0.0.1:{server.server_port}/"
    query=urllib.parse.urlencode({"client_id":client["client_id"],"redirect_uri":redirect,
        "response_type":"code","scope":"https://www.googleapis.com/auth/drive",
        "access_type":"offline","prompt":"consent","state":state})
    print("Opening Google consent. This requests Drive access for the existing release folder.")
    webbrowser.open("https://accounts.google.com/o/oauth2/v2/auth?"+query)
    server.timeout=180
    server.handle_request();server.server_close()
    if "code" not in response:raise SystemExit("OAuth did not complete")
    body=urllib.parse.urlencode({"client_id":client["client_id"],"client_secret":client["client_secret"],
        "code":response["code"][0],"grant_type":"authorization_code","redirect_uri":redirect}).encode()
    try:
        with urllib.request.urlopen("https://oauth2.googleapis.com/token",data=body,timeout=60) as r:
            token=json.load(r)
    except Exception:raise SystemExit("Token exchange failed; no credentials were printed")
    if "refresh_token" not in token:raise SystemExit("No offline refresh token returned")
    for name,value in {"GDRIVE_CLIENT_ID":client["client_id"],
                       "GDRIVE_CLIENT_SECRET":client["client_secret"],
                       "GDRIVE_REFRESH_TOKEN":token["refresh_token"]}.items():
        r=subprocess.run(["gh","secret","set",name,"--repo",a.repository,"--env","drive-release"],
                         input=value,text=True,capture_output=True)
        if r.returncode:raise SystemExit("Could not save "+name+"; check GitHub environment permissions")
    print("Saved three GitHub Environment Secrets. No credentials were written to this repository.")

if __name__=="__main__":main()
