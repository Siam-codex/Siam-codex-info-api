import asyncio
import time
import httpx
import json
import os
import sys
from flask import Flask, request, jsonify
from flask_cors import CORS
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import base64
from datetime import datetime, timedelta
from google.protobuf import json_format
import threading

# ============= Proto Files Import =============
try:
    import FreeFire_pb2, main_pb2, AccountPersonalShow_pb2
    import GetOutfit_pb2
    print("✅ Proto files imported successfully")
except ImportError as e:
    print(f"❌ Proto import error: {e}")
    sys.exit(1)

# =============================================
# 🔧 কনফিগারেশন
# =============================================

RELEASEVERSION = "OB54"
USERAGENT = "Dalvik/2.1.0 (Linux; U; Android 14; CPH2095 Build/RKQ1.211119.001)"

MAIN_KEY = base64.b64decode('WWcmdGMlREV1aDYlWmNeOA==')
MAIN_IV = base64.b64decode('Nm95WkRyMjJFM3ljaGpNJQ==')

JWT_API_URL = "http://shappno-jwt-api-ob54.vercel.app/token"

ACCOUNT_CREDENTIALS = {
    "BD": {"uid": "4740711518", "password": "CREATE_BY_SHAPPNO_GAMING_WVoR1ols"},
    "IND": {"uid": "4269013803", "password": "MG24_GAMER_XSBOS_BY_SPIDEERIO_GAMING_TE5NG"},
    "ME": {"uid": "4269012488", "password": "MG24_GAMER_U27YB_BY_SPIDEERIO_GAMING_0PNCN"},
    "SG": {"uid": "4269012488", "password": "MG24_GAMER_U27YB_BY_SPIDEERIO_GAMING_0PNCN"},
    "ID": {"uid": "4269012488", "password": "MG24_GAMER_U27YB_BY_SPIDEERIO_GAMING_0PNCN"},
    "TH": {"uid": "4269012488", "password": "MG24_GAMER_U27YB_BY_SPIDEERIO_GAMING_0PNCN"},
    "VN": {"uid": "4269012488", "password": "MG24_GAMER_U27YB_BY_SPIDEERIO_GAMING_0PNCN"},
    "PK": {"uid": "4269012488", "password": "MG24_GAMER_U27YB_BY_SPIDEERIO_GAMING_0PNCN"},
    "BR": {"uid": "4269012488", "password": "MG24_GAMER_U27YB_BY_SPIDEERIO_GAMING_0PNCN"},
    "US": {"uid": "4269012488", "password": "MG24_GAMER_U27YB_BY_SPIDEERIO_GAMING_0PNCN"},
    "EU": {"uid": "4269012488", "password": "MG24_GAMER_U27YB_BY_SPIDEERIO_GAMING_0PNCN"}
}

REGION_CONFIG = {
    "BD": {"server_url": "https://loginbp.ggblueshark.com", "release_version": "OB54", "client_version": "1.124.0"},
    "IND": {"server_url": "https://loginbp.ggpolarbear.com", "release_version": "OB54", "client_version": "1.124.0"},
    "ME": {"server_url": "https://loginbp.ggblueshark.com", "release_version": "OB54", "client_version": "1.124.0"},
    "SG": {"server_url": "https://loginbp.ggblueshark.com", "release_version": "OB54", "client_version": "1.124.0"},
    "ID": {"server_url": "https://loginbp.ggblueshark.com", "release_version": "OB54", "client_version": "1.124.0"},
    "TH": {"server_url": "https://loginbp.ggblueshark.com", "release_version": "OB54", "client_version": "1.124.0"},
    "VN": {"server_url": "https://loginbp.ggblueshark.com", "release_version": "OB54", "client_version": "1.124.0"},
    "PK": {"server_url": "https://loginbp.ggblueshark.com", "release_version": "OB54", "client_version": "1.124.0"},
    "BR": {"server_url": "https://loginbp.ggpolarbear.com", "release_version": "OB54", "client_version": "1.124.0"},
    "US": {"server_url": "https://loginbp.ggpolarbear.com", "release_version": "OB54", "client_version": "1.124.0"},
    "EU": {"server_url": "https://loginbp.ggblueshark.com", "release_version": "OB54", "client_version": "1.124.0"}
}

REGION_PRIORITY = ["BD", "IND", "ME", "SG", "ID", "TH", "VN", "PK", "BR", "US", "EU"]

# === Flask App Setup ===
app = Flask(__name__)
CORS(app)

# Global Event Loop for Async Sync Bridge
ASYNC_LOOP = asyncio.new_event_loop()

def start_async_loop(loop):
    asyncio.set_event_loop(loop)
    loop.run_forever()

threading.Thread(target=start_async_loop, args=(ASYNC_LOOP,), daemon=True).start()

def run_async(coro):
    """Safe helper to run async coroutines from synchronous Flask routes"""
    return asyncio.run_coroutine_threadsafe(coro, ASYNC_LOOP).result()

# =============================================
# 🔑 Helper Encryption & Proto Functions
# =============================================

def aes_cbc_encrypt(key: bytes, iv: bytes, plaintext: bytes) -> bytes:
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return cipher.encrypt(pad(plaintext, AES.block_size))

async def json_to_proto(json_data: str, proto_message) -> bytes:
    json_format.ParseDict(json.loads(json_data), proto_message)
    return proto_message.SerializeToString()

async def get_access_token(account: str):
    url = "https://ffmconnect.live.gop.garenanow.com/oauth/guest/token/grant"
    payload = account + "&response_type=token&client_type=2&client_secret=2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3&client_id=100067"
    headers = {'User-Agent': USERAGENT, 'Content-Type': "application/x-www-form-urlencoded"}
    
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, data=payload, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get("access_token"), data.get("open_id")
                await asyncio.sleep(2)
        except:
            await asyncio.sleep(2)
    return None, None

async def get_jwt_token_from_api(region: str):
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{JWT_API_URL}?region={region}")
            if response.status_code == 200:
                data = response.json()
                token = data.get("token")
                server_url = data.get("server_url")
                if token and server_url:
                    return {
                        "token": f"Bearer {token}",
                        "server_url": server_url,
                        "expires_at": time.time() + 25200
                    }
            return None
    except Exception as e:
        print(f"⚠️ JWT API error for {region}: {e}")
        return None

# =============================================
# 🔄 Token Manager
# =============================================

class TokenManager:
    def __init__(self):
        self.tokens = {}
        self.lock = asyncio.Lock()
    
    async def get_token(self, region: str):
        async with self.lock:
            token_info = self.tokens.get(region)
            if token_info and token_info.get('expires_at', 0) > time.time():
                return token_info
            
            print(f"🔄 Getting token for {region} from JWT API...")
            token_info = await get_jwt_token_from_api(region)
            
            if not token_info:
                print(f"⚠️ JWT API failed for {region}, using backup...")
                token_info = await self.generate_token_backup(region)
            
            if token_info:
                self.tokens[region] = token_info
                return token_info
            
            return None
    
    async def generate_token_backup(self, region: str):
        try:
            cred = ACCOUNT_CREDENTIALS.get(region, ACCOUNT_CREDENTIALS["ME"])
            account = f"uid={cred['uid']}&password={cred['password']}"
            
            token_val, open_id = await get_access_token(account)
            if not token_val or not open_id:
                return None
            
            body = json.dumps({
                "open_id": open_id, 
                "open_id_type": "4", 
                "login_token": token_val, 
                "orign_platform_type": "4"
            })
            proto_bytes = await json_to_proto(body, FreeFire_pb2.LoginReq())
            payload = aes_cbc_encrypt(MAIN_KEY, MAIN_IV, proto_bytes)
            
            config = REGION_CONFIG.get(region, REGION_CONFIG["ME"])
            url = f"{config['server_url']}/MajorLogin"
            
            headers = {
                'User-Agent': USERAGENT,
                'Connection': "Keep-Alive",
                'Accept-Encoding': "gzip",
                'Content-Type': "application/octet-stream",
                'Expect': "100-continue",
                'X-Unity-Version': "2018.4.11f1",
                'X-GA': "v1 1",
                'ReleaseVersion': config['release_version']
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, data=payload, headers=headers)
                if resp.status_code != 200:
                    return None
                
                login_res = FreeFire_pb2.LoginRes()
                login_res.ParseFromString(resp.content)
                msg_json = json_format.MessageToJson(login_res)
                msg = json.loads(msg_json)
                
                token_info = {
                    'token': f"Bearer {msg.get('token','0')}",
                    'region': msg.get('lockRegion','0'),
                    'server_url': msg.get('serverUrl','0'),
                    'expires_at': time.time() + 25200
                }
                return token_info
                
        except Exception as e:
            print(f"❌ Backup token error for {region}: {e}")
            return None

token_manager = TokenManager()

# Pre-fetch initial tokens
async def init_tokens():
    for region in ["BD", "IND", "ME"]:
        try:
            await token_manager.get_token(region)
        except Exception as e:
            print(f"Failed to prefetch token for {region}: {e}")

run_async(init_tokens())

# =============================================
# 🛠 Async Player Info Retrieval
# =============================================

async def GetAccountInformation(uid, region):
    try:
        token_info = await token_manager.get_token(region)
        if not token_info:
            return None
        
        token = token_info['token']
        server_url = token_info['server_url']
        config = REGION_CONFIG.get(region, REGION_CONFIG["ME"])
        
        payload = await json_to_proto(json.dumps({'a': uid, 'b': '7'}), main_pb2.GetPlayerPersonalShow())
        data_enc = aes_cbc_encrypt(MAIN_KEY, MAIN_IV, payload)
        
        headers = {
            'User-Agent': USERAGENT,
            'Connection': "Keep-Alive",
            'Accept-Encoding': "gzip",
            'Content-Type': "application/octet-stream",
            'Expect': "100-continue",
            'Authorization': token,
            'X-Unity-Version': "2018.4.11f1",
            'X-GA': "v1 1",
            'ReleaseVersion': config['release_version']
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(server_url + '/GetPlayerPersonalShow', data=data_enc, headers=headers)
            if resp.status_code != 200:
                return None
            
            account_info = AccountPersonalShow_pb2.AccountPersonalShowInfo()
            account_info.ParseFromString(resp.content)
            result = json.loads(json_format.MessageToJson(account_info))
            
            is_banned = result.get("isBanned", False)
            result["ban_status"] = "🔴 BANNED" if is_banned else "🟢 UNBANNED"
            return result
            
    except Exception as e:
        print(f"❌ GetAccountInformation error: {e}")
        return None

async def async_get_item_name(item_id):
    if not item_id or item_id in ["0", 0]:
        return "N/A"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"https://api.danger.workers.dev/item/{item_id}")
            if resp.status_code == 200:
                return resp.json().get("name", str(item_id))
    except:
        pass
    return str(item_id)

def get_rank_name(rp):
    try:
        rp = int(rp)
    except:
        return "N/A"
    if rp == 0: return "Bronze I"
    if rp < 100: return "Bronze II"
    if rp < 200: return "Bronze III"
    if rp < 300: return "Silver I"
    if rp < 400: return "Silver II"
    if rp < 500: return "Silver III"
    if rp < 600: return "Gold I"
    if rp < 700: return "Gold II"
    if rp < 800: return "Gold III"
    if rp < 900: return "Platinum I"
    if rp < 1000: return "Platinum II"
    if rp < 1100: return "Platinum III"
    if rp < 1200: return "Diamond I"
    if rp < 1300: return "Diamond II"
    if rp < 1400: return "Diamond III"
    if rp < 1500: return "Heroic"
    if rp < 2000: return "Master"
    return "Grandmaster"

def ts_to_bst(ts):
    try:
        dt = datetime.fromtimestamp(int(ts)) + timedelta(hours=6)
        return dt.strftime("%d %b %Y at %I:%M:%S %p") + " (BST)"
    except:
        return "N/A"

# =============================================
# 🚀 Flask Endpoints
# =============================================

@app.route('/info')
def get_full_info():
    uid = request.args.get('uid')
    if not uid:
        return jsonify({"error": "UID required"}), 400
    
    try:
        uid_int = int(uid)
    except:
        return jsonify({"error": "Invalid UID"}), 400
    
    account_data = None
    used_region = None
    
    for region in REGION_PRIORITY:
        print(f"🌍 Trying {region}...")
        try:
            data = run_async(GetAccountInformation(uid_int, region))
            if data:
                account_data = data
                used_region = region
                print(f"✅ Success with {region}")
                break
        except Exception as e:
            print(f"⚠️ {region} error: {e}")
            continue
    
    if not account_data:
        return jsonify({"error": "Player not found"}), 404
    
    basic = account_data.get("basicInfo", {})
    clan = account_data.get("clanBasicInfo", {})
    social = account_data.get("socialInfo", {})
    pet = account_data.get("petInfo", {})
    captain = account_data.get("captainBasicInfo", {})
    credit = account_data.get("creditScoreInfo", {})
    
    prime_level = "N/A"
    try:
        prime_data = basic.get("primeLevel")
        if isinstance(prime_data, dict):
            prime_level = prime_data.get("level", "N/A")
        elif prime_data is not None:
            prime_level = str(prime_data)
    except:
        pass
    
    # Async Fetch Item Names
    title_name = run_async(async_get_item_name(basic.get("title", "0")))
    pet_name = run_async(async_get_item_name(pet.get("id", "0")))
    pet_skill = run_async(async_get_item_name(pet.get("selectedSkillId", "0")))
    pet_skin = run_async(async_get_item_name(pet.get("skinId", "0")))
    captain_title = run_async(async_get_item_name(captain.get("title", "0")))

    response = {
        "status": "success",
        "server_used": used_region,
        "BanStatus": account_data.get("ban_status", "❓ UNKNOWN"),
        "BasicInformation": {
            "PrimeLevel": prime_level,
            "Name": basic.get("nickname", "N/A"),
            "UID": uid,
            "Level": basic.get("level", "N/A"),
            "Exp": basic.get("exp", "N/A"),
            "Region": basic.get("region", "N/A"),
            "Likes": basic.get("liked", "N/A"),
            "HonorScore": credit.get("creditScore", "N/A"),
            "CelebrityStatus": "Yes" if basic.get("showBrRank") else "No",
            "Title": title_name,
            "Signature": social.get("signature", "N/A")
        },
        "ActivityInformation": {
            "MostRecentOB": basic.get("releaseVersion", "N/A"),
            "BooyahPass": "Yes" if basic.get("hasElitePass") else "No",
            "CurrentBpBadges": basic.get("badgeCnt", "N/A"),
            "BRRank": get_rank_name(basic.get("rankingPoints", 0)),
            "BRPoints": basic.get("rankingPoints", 0),
            "ShowBRRank": "True" if basic.get("showBrRank") else "False",
            "ShowCSRank": "True" if basic.get("showCsRank") else "False",
            "CreatedAt": ts_to_bst(basic.get("createAt", 0)),
            "LastLogin": ts_to_bst(basic.get("lastLoginAt", 0))
        },
        "GuildInformation": {
            "GuildName": clan.get("clanName", "No Guild"),
            "GuildID": clan.get("clanId", "N/A"),
            "GuildLevel": clan.get("clanLevel", "N/A"),
            "LiveMembers": clan.get("memberNum", "N/A"),
            "MaxMembers": clan.get("capacity", "N/A")
        },
        "PetDetails": {
            "Equipped": "Yes" if pet.get("isSelected") else "No",
            "PetNick": pet.get("name", "N/A"),
            "PetType": pet_name,
            "PetSkill": pet_skill,
            "PetSkin": pet_skin,
            "PetExp": pet.get("exp", "N/A"),
            "PetLevel": pet.get("level", "N/A")
        },
        "LeaderInformation": {
            "Name": captain.get("nickname", "N/A"),
            "UID": captain.get("accountId", "N/A"),
            "Level": captain.get("level", "N/A"),
            "Region": captain.get("region", "N/A"),
            "BooyahPass": "Yes" if captain.get("hasElitePass") else "No",
            "CreatedAt": ts_to_bst(captain.get("createAt", 0)),
            "LastLogin": ts_to_bst(captain.get("lastLoginAt", 0)),
            "MostRecentOB": captain.get("releaseVersion", "N/A"),
            "Title": captain_title,
            "BpBadges": captain.get("badgeCnt", "N/A"),
            "BRRank": get_rank_name(captain.get("rankingPoints", 0)),
            "BRPoints": captain.get("rankingPoints", 0)
        }
    }
    
    return jsonify(response)

@app.route('/')
def home():
    return jsonify({
        "status": "running",
        "version": "OB54",
        "endpoint": "/info?uid=UID",
        "example": "/info?uid=2084018498",
        "priority": "BD → IND → ME → Others",
        "credit": "@SIAM_CODEX"
    })

@app.route('/status')
def token_status():
    status = {}
    for region, info in token_manager.tokens.items():
        expires_in = info['expires_at'] - time.time()
        status[region] = {"has_token": True, "expires_in": f"{expires_in/3600:.1f} hours"}
    return jsonify({"total_tokens": len(token_manager.tokens), "tokens": status})

@app.route('/refresh')
def refresh_tokens():
    async def refresh():
        for region in ["BD", "IND", "ME"]:
            await token_manager.get_token(region)
    run_async(refresh())
    return jsonify({"status": "refreshed", "count": len(token_manager.tokens)})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5004))
    app.run(host='0.0.0.0', port=port, debug=False)