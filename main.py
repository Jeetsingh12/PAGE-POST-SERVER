import os
import time
import threading
import asyncio
import json
import uuid
import requests
import re
from flask import Flask, request, redirect, render_template_string, flash

# --- Library Change: fbchat_muqit to fbmq ---
try:
    # Use fbmq (Facebook Messenger Quality) library
    from fbmq import Client
    FBCHAT_AVAILABLE = True
except ImportError:
    FBCHAT_AVAILABLE = False
    Client = None
# ---------------------------------------------

app = Flask(__name__)
app.secret_key = "raj_secret_key_2025"
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024

TEMP_FOLDER = os.path.abspath("temp_cookies")
os.makedirs(TEMP_FOLDER, exist_ok=True)

ACTIVE_SENDERS = {}
SENDER_LOGS = {}

HTML = """
<!doctype html>
<html>
<head>
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>FB Group Sender - 24/7</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
<style>
*{box-sizing:border-box;margin:0;padding:0;}
body{
  font-family: 'Segoe UI', Tahoma, sans-serif;
  background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
  color: #e0e0e0;
  min-height: 100vh;
}
.container{max-width:900px;margin:0 auto;padding:15px;}
.header{
  background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
  padding:25px;
  border-radius:15px;
  margin-bottom:25px;
  box-shadow: 0 10px 40px rgba(102,126,234,0.4);
  text-align:center;
}
.header h1{margin:0;font-size:28px;color:#fff;text-shadow:2px 2px 4px rgba(0,0,0,0.3);}
.header p{margin:8px 0 0;color:#ddd;font-size:14px;}

.card{
  background: linear-gradient(145deg, #1a1a2e 0%, #16213e 100%);
  border-radius:15px;
  padding:22px;
  margin-bottom:20px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.3);
  border: 1px solid rgba(255,255,255,0.1);
}
.card-title{
  font-size:18px;
  font-weight:bold;
  color:#00d4ff;
  margin-bottom:18px;
  padding-bottom:12px;
  border-bottom:2px solid rgba(0,212,255,0.3);
  display:flex;
  align-items:center;
  gap:10px;
}

.form-group{margin-bottom:16px;}
.label{color:#00d4ff;font-size:14px;font-weight:bold;display:block;margin-bottom:6px;}
.sublabel{color:#888;font-size:11px;margin-bottom:6px;}

.input, .textarea{
  width:100%;
  padding:12px 15px;
  border-radius:10px;
  background: rgba(0,0,0,0.4);
  border: 1px solid rgba(0,212,255,0.2);
  color:#fff;
  font-size:14px;
  transition: all 0.3s ease;
}
.input:focus, .textarea:focus{
  outline:none;
  border-color:#00d4ff;
  box-shadow: 0 0 15px rgba(0,212,255,0.3);
}
.textarea{min-height:100px;resize:vertical;font-family:monospace;}

.file-input{
  background: linear-gradient(145deg, #1e3a5f 0%, #0d2137 100%);
  border: 2px dashed rgba(0,212,255,0.4);
  border-radius:10px;
  padding:20px;
  text-align:center;
  cursor:pointer;
  transition: all 0.3s ease;
}
.file-input:hover{border-color:#00d4ff;background:rgba(0,212,255,0.1);}
.file-input input{display:none;}
.file-input span{color:#00d4ff;font-size:14px;}

.btn{
  padding:12px 25px;
  border-radius:25px;
  border:none;
  cursor:pointer;
  font-size:14px;
  font-weight:bold;
  transition: all 0.3s ease;
  text-decoration:none;
  display:inline-flex;
  align-items:center;
  gap:8px;
}
.btn-success{
  background: linear-gradient(90deg, #00ff88 0%, #00cc6a 100%);
  color:#000;
  box-shadow: 0 5px 20px rgba(0,255,136,0.4);
}
.btn-success:hover{transform:translateY(-2px);}

.btn-danger{
  background: linear-gradient(90deg, #ff4757 0%, #ff3838 100%);
  color:#fff;
  box-shadow: 0 5px 20px rgba(255,71,87,0.4);
}
.btn-danger:hover{transform:translateY(-2px);}

.btn-primary{
  background: linear-gradient(90deg, #00d4ff 0%, #0099cc 100%);
  color:#000;
  box-shadow: 0 5px 20px rgba(0,212,255,0.4);
}
.btn-primary:hover{transform:translateY(-2px);}

.btn-small{padding:8px 15px;font-size:12px;}

.row{display:flex;gap:15px;flex-wrap:wrap;}
.col{flex:1;min-width:200px;}

.sender-card{
  background: linear-gradient(145deg, #1a1a2e 0%, #0f3460 100%);
  border-radius:12px;
  padding:15px;
  margin-bottom:15px;
  border-left: 4px solid #00ff88;
}
.sender-card.stopped{border-left-color:#ff4757;}
.sender-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;}
.sender-id{font-size:11px;color:#888;font-family:monospace;}
.sender-target{font-size:16px;color:#00d4ff;font-weight:bold;}
.sender-status{
  padding:5px 12px;
  border-radius:20px;
  font-size:11px;
  font-weight:bold;
}
.status-running{background:#00ff88;color:#000;}
.status-stopped{background:#ff4757;color:#fff;}
.sender-log{
  background:rgba(0,0,0,0.5);
  border-radius:8px;
  padding:10px;
  font-family:monospace;
  font-size:11px;
  height:120px;
  overflow-y:auto;
  color:#aaffaa;
  margin-top:10px;
  white-space:pre-wrap;
}
.sender-actions{margin-top:12px;display:flex;gap:10px;flex-wrap:wrap;}

.flash{
  padding:12px 18px;
  border-radius:10px;
  margin-bottom:15px;
  font-size:14px;
  display:flex;
  align-items:center;
  gap:10px;
}
.flash-success{background:rgba(0,255,136,0.2);border:1px solid #00ff88;color:#00ff88;}
.flash-error{background:rgba(255,71,87,0.2);border:1px solid #ff4757;color:#ff4757;}

.stats-box{
  display:flex;
  gap:15px;
  flex-wrap:wrap;
  margin-bottom:25px;
}
.stat{
  background: linear-gradient(145deg, #2d1b69 0%, #11998e 100%);
  padding:18px 25px;
  border-radius:12px;
  text-align:center;
  flex:1;
  min-width:130px;
}
.stat-value{font-size:28px;font-weight:bold;color:#fff;}
.stat-label{font-size:12px;color:#ddd;margin-top:5px;}

.divider{border:none;border-top:1px solid rgba(255,255,255,0.1);margin:20px 0;}

@keyframes pulse{0%,100%{opacity:1;}50%{opacity:0.5;}}
.pulse{animation:pulse 1.5s infinite;}

.footer{
  background: linear-gradient(145deg, #1a1a2e 0%, #16213e 100%);
  border-radius:15px;
  padding:20px;
  margin-top:30px;
  text-align:center;
  border: 1px solid rgba(255,255,255,0.1);
}
.footer-name{
  font-size:22px;
  font-weight:bold;
  color:#00d4ff;
  margin-bottom:15px;
}
.footer-contact{
  display:flex;
  justify-content:center;
  gap:20px;
  flex-wrap:wrap;
}
.footer-link{
  display:flex;
  align-items:center;
  gap:8px;
  color:#fff;
  text-decoration:none;
  padding:12px 22px;
  border-radius:25px;
  font-size:14px;
  font-weight:bold;
}
.footer-link.whatsapp{background: linear-gradient(90deg, #25D366 0%, #128C7E 100%);}
.footer-link.facebook{background: linear-gradient(90deg, #1877F2 0%, #0d5ecc 100%);}
.footer-link:hover{transform:translateY(-2px);}

.info-box{
  background: rgba(255,165,2,0.15);
  border: 1px solid rgba(255,165,2,0.4);
  border-radius:10px;
  padding:12px 15px;
  margin-bottom:18px;
  font-size:12px;
  color:#ffa502;
}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1><i class="fas fa-paper-plane"></i> FB GROUP SENDER</h1>
    <p>24/7 Non-Stop Group Message Sender - Cookies Based</p>
  </div>

  {% with messages = get_flashed_messages(with_categories=true) %}
    {% if messages %}
      {% for category, message in messages %}
        <div class="flash flash-{{ category }}"><i class="fas {{ 'fa-check-circle' if category == 'success' else 'fa-exclamation-circle' }}"></i> {{ message }}</div>
      {% endfor %}
    {% endif %}
  {% endwith %}

  <div class="stats-box">
    <div class="stat">
      <div class="stat-value">{{ active_count }}</div>
      <div class="stat-label">Active Senders</div>
    </div>
    <div class="stat">
      <div class="stat-value">{{ total_count }}</div>
      <div class="stat-label">Total Created</div>
    </div>
    <div class="stat">
      <div class="stat-value {% if fbchat_available %}pulse{% endif %}">{{ 'ON' if fbchat_available else 'OFF' }}</div>
      <div class="stat-label">Library Status (fbmq)</div>
    </div>
  </div>

  <div class="card">
    <div class="card-title"><i class="fas fa-plus-circle"></i> Create New Sender</div>
    
    <div class="info-box">
      <i class="fas fa-info-circle"></i> Cookies C3C/J2Team format mein paste karo. Group ID aur messages file upload karo.
    </div>
    
    <form method="POST" action="/create" enctype="multipart/form-data">
      
      <div class="form-group">
        <label class="label"><i class="fas fa-cookie"></i> Cookies JSON</label>
        <div class="sublabel">C3C/J2Team format - c_user, xs required</div>
        <textarea class="textarea" name="cookies" placeholder='[{"key":"c_user","value":"xxx"}, {"key":"xs","value":"xxx"}]' required></textarea>
      </div>

      <hr class="divider">

      <div class="form-group">
        <label class="label"><i class="fas fa-users"></i> Target Group ID</label>
        <div class="sublabel">Facebook Group ka ID daalo jahan message bhejne hain</div>
        <input class="input" name="target_id" placeholder="e.g. 7891234567890123" required>
      </div>

      <div class="form-group">
        <label class="label"><i class="fas fa-file-alt"></i> Messages File (.txt)</label>
        <div class="sublabel">Har line ek message - file upload karo</div>
        <label class="file-input">
          <input type="file" name="messages_file" accept=".txt" required>
          <span><i class="fas fa-upload"></i> Click to upload messages.txt</span>
        </label>
      </div>

      <hr class="divider">

      <div class="row">
        <div class="col">
          <div class="form-group">
            <label class="label">Prefix (Optional)</label>
            <input class="input" name="prefix" placeholder="e.g. [Bot]">
          </div>
        </div>
        <div class="col">
          <div class="form-group">
            <label class="label">Delay (Seconds)</label>
            <input class="input" name="delay" type="number" step="1" min="3" value="5">
          </div>
        </div>
        <div class="col">
          <div class="form-group">
            <label class="label">Sender Name</label>
            <input class="input" name="sender_name" placeholder="e.g. MyGroup">
          </div>
        </div>
      </div>

      <div style="margin-top:20px;text-align:center;">
        <button class="btn btn-success" type="submit" style="width:100%;max-width:400px;padding:15px;">
          <i class="fas fa-paper-plane"></i> START SENDER
        </button>
      </div>
    </form>
  </div>

  <div class="card">
    <div class="card-title"><i class="fas fa-list"></i> Active Senders ({{ active_count }})</div>
    
    {% if senders %}
      {% for sid, sender in senders.items() %}
        <div class="sender-card {% if not sender.running %}stopped{% endif %}">
          <div class="sender-header">
            <div>
              <div class="sender-id">ID: {{ sid[:8] }}...</div>
              <div class="sender-target">{{ sender.name or 'Sender' }}</div>
            </div>
            <span class="sender-status {% if sender.running %}status-running{% else %}status-stopped{% endif %}">
              {{ 'RUNNING' if sender.running else 'STOPPED' }}
            </span>
          </div>
          <div style="font-size:12px;color:#888;margin-bottom:5px;">
            <i class="fas fa-users"></i> Group: {{ sender.target_id }} | 
            <i class="fas fa-envelope"></i> Messages: {{ sender.msg_count }} | 
            <i class="fas fa-clock"></i> Delay: {{ sender.delay }}s |
            <i class="fas fa-check"></i> Sent: {{ sender.sent_count }}
          </div>
          <div class="sender-log">{{ sender.log }}</div>
          <div class="sender-actions">
            {% if sender.running %}
              <a href="/stop/{{ sid }}" class="btn btn-danger btn-small"><i class="fas fa-stop"></i> STOP</a>
            {% else %}
              <a href="/restart/{{ sid }}" class="btn btn-success btn-small"><i class="fas fa-play"></i> RESTART</a>
              <a href="/delete/{{ sid }}" class="btn btn-danger btn-small"><i class="fas fa-trash"></i> DELETE</a>
            {% endif %}
          </div>
        </div>
      {% endfor %}
    {% else %}
      <div style="text-align:center;color:#888;padding:30px;">
        <i class="fas fa-inbox" style="font-size:40px;margin-bottom:15px;display:block;"></i>
        Koi active sender nahi hai. Upar form se naya create karo!
      </div>
    {% endif %}
  </div>

  <div style="text-align:center;margin-top:20px;">
    <a href="/" class="btn btn-primary"><i class="fas fa-sync-alt"></i> REFRESH</a>
    {% if active_count > 0 %}
    <a href="/stop_all" class="btn btn-danger" style="margin-left:10px;"><i class="fas fa-stop"></i> STOP ALL</a>
    {% endif %}
  </div>

  <div class="footer">
    <div class="footer-name"><i class="fas fa-user-circle"></i> Raj Thakur</div>
    <div class="footer-contact">
      <a href="https://wa.me/919695003501" target="_blank" class="footer-link whatsapp">
        <i class="fab fa-whatsapp"></i> 9695003501
      </a>
      <a href="https://www.facebook.com/profile.php?id=61584417410900" target="_blank" class="footer-link facebook">
        <i class="fab fa-facebook"></i> Facebook
      </a>
    </div>
  </div>

</div>

<script>
setTimeout(function(){ location.reload(); }, 4000);
document.querySelectorAll('.file-input input').forEach(function(input){
  input.addEventListener('change', function(){
    var span = this.parentElement.querySelector('span');
    if(this.files.length > 0){
      span.innerHTML = '<i class="fas fa-check-circle"></i> ' + this.files[0].name;
      span.style.color = '#00ff88';
    }
  });
});
</script>
</body>
</html>
"""


def get_sender_log(sid):
    return SENDER_LOGS.get(sid, "")

def append_sender_log(sid, text):
    timestamp = time.strftime("[%H:%M:%S] ")
    log_entry = timestamp + str(text) + "\n"
    if sid not in SENDER_LOGS:
        SENDER_LOGS[sid] = ""
    SENDER_LOGS[sid] += log_entry
    if len(SENDER_LOGS[sid]) > 5000:
        SENDER_LOGS[sid] = SENDER_LOGS[sid][-3000:]
    print(f"[{sid[:8]}] {text}")

def parse_cookies(cookies_text):
    try:
        cookies_data = json.loads(cookies_text.strip())
        if isinstance(cookies_data, list):
            cookies_dict = {}
            for cookie in cookies_data:
                if isinstance(cookie, dict):
                    name = cookie.get('name') or cookie.get('Name') or cookie.get('key')
                    value = cookie.get('value') or cookie.get('Value')
                    if name and value:
                        cookies_dict[name] = value
            return cookies_dict
        elif isinstance(cookies_data, dict):
            return cookies_data
        return None
    except:
        return None

def create_cookies_file(cookies_dict):
    cookies_list = []
    # fbmq expects this specific format for some functions/internal use
    for name, value in cookies_dict.items():
        cookies_list.append({
            "name": name,
            "value": value,
            "domain": ".facebook.com",
            "path": "/",
            "secure": True,
            "httpOnly": True
        })
    return cookies_list


async def sender_worker(sid, cookies_dict, messages_list, target_id, prefix, delay_seconds):
    cookies_path = None
    
    try:
        append_sender_log(sid, "Starting sender...")
        append_sender_log(sid, f"Target Group: {target_id}")
        append_sender_log(sid, f"Messages: {len(messages_list)}")
        append_sender_log(sid, f"Delay: {delay_seconds}s")
        
        if not FBCHAT_AVAILABLE:
            append_sender_log(sid, "ERROR: fbmq library not installed!")
            append_sender_log(sid, "Install with: pip install fbmq")
            ACTIVE_SENDERS[sid]['running'] = False
            return

        cookies_list = create_cookies_file(cookies_dict)
        cookies_path = os.path.join(TEMP_FOLDER, f"cookies_{sid}.json")
        with open(cookies_path, 'w') as f:
            json.dump(cookies_list, f)

        append_sender_log(sid, "Connecting to Facebook with fbmq...")
        
        try:
            # fbmq uses the client constructor for cookies file path
            # It also has async capabilities
            bot = Client(cookies_file_path=cookies_path)
            # Login and start the client session
            await bot.start() 
            
            if bot.uid:
                append_sender_log(sid, f"LOGIN SUCCESS! UID: {bot.uid}")
            else:
                append_sender_log(sid, "Login failed - invalid cookies!")
                ACTIVE_SENDERS[sid]['running'] = False
                return
        except Exception as e:
            append_sender_log(sid, f"Login error: {str(e)[:80]}")
            ACTIVE_SENDERS[sid]['running'] = False
            return

        count = 0
        round_num = 1
        fail_count = 0
        max_fails = 5
        
        while ACTIVE_SENDERS.get(sid, {}).get('running', False):
            append_sender_log(sid, f"=== Round {round_num} Starting ===")
            
            for i, msg in enumerate(messages_list):
                if not ACTIVE_SENDERS.get(sid, {}).get('running', False):
                    break
                
                text = f"{prefix} {msg}" if prefix else msg
                
                try:
                    # Target ID is passed directly. fbmq handles sending to groups/threads.
                    await bot.send_message(text, target_id) 
                    count += 1
                    fail_count = 0
                    ACTIVE_SENDERS[sid]['sent_count'] = count
                    display = text[:35] + "..." if len(text) > 35 else text
                    append_sender_log(sid, f"[OK] #{count}: {display}")
                except Exception as e:
                    fail_count += 1
                    error_msg = str(e)[:60]
                    # The error might be 'group not found' or 'rate limit'
                    append_sender_log(sid, f"[FAIL] {error_msg} (Attempt {fail_count}/{max_fails})")
                    
                    if fail_count >= max_fails:
                        # Increased pause for multiple failures
                        append_sender_log(sid, f"Too many fails ({max_fails}). Pausing 60s...")
                        await asyncio.sleep(60) 
                        fail_count = 0
                
                await asyncio.sleep(delay_seconds)
            
            round_num += 1
            append_sender_log(sid, f"Round {round_num-1} complete. Total sent: {count}")
            
    except Exception as ex:
        append_sender_log(sid, f"Major Error: {str(ex)[:80]}")
    finally:
        if cookies_path and os.path.exists(cookies_path):
            try:
                os.remove(cookies_path)
            except:
                pass
        
        # Ensure the bot client is stopped gracefully if it was created
        if 'bot' in locals() and bot:
            try:
                await bot.logout() 
            except:
                pass

        ACTIVE_SENDERS[sid]['running'] = False
        append_sender_log(sid, "Sender stopped.")


def start_sender(sid, cookies_dict, messages_list, target_id, prefix, delay, name):
    ACTIVE_SENDERS[sid] = {
        'running': True,
        'target_id': target_id,
        'msg_count': len(messages_list),
        'delay': delay,
        'name': name,
        'sent_count': 0,
        'cookies_dict': cookies_dict,
        'messages_list': messages_list,
        'prefix': prefix
    }
    SENDER_LOGS[sid] = ""
    
    def runner():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        # Note: If fbmq client is used, the library uses the provided delay and handles retries better.
        loop.run_until_complete(sender_worker(sid, cookies_dict, messages_list, target_id, prefix, delay))
        loop.close()
    
    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    ACTIVE_SENDERS[sid]['thread'] = thread


@app.route("/")
def index():
    senders_data = {}
    for sid, data in ACTIVE_SENDERS.items():
        senders_data[sid] = {
            'running': data.get('running', False),
            'target_id': data.get('target_id', ''),
            'msg_count': data.get('msg_count', 0),
            'delay': data.get('delay', 5),
            'name': data.get('name', ''),
            'sent_count': data.get('sent_count', 0),
            'log': get_sender_log(sid)[-2000:]
        }
    
    active_count = sum(1 for s in ACTIVE_SENDERS.values() if s.get('running'))
    
    return render_template_string(
        HTML,
        senders=senders_data,
        active_count=active_count,
        total_count=len(ACTIVE_SENDERS),
        # Updated this flag display
        fbchat_available=FBCHAT_AVAILABLE
    )


@app.route("/create", methods=["POST"])
def create():
    cookies_text = request.form.get("cookies", "").strip()
    
    if not cookies_text:
        flash("Cookies JSON required!", "error")
        return redirect("/")
    
    cookies_dict = parse_cookies(cookies_text)
    if not cookies_dict or 'c_user' not in cookies_dict:
        flash("Invalid cookies! c_user cookie missing.", "error")
        return redirect("/")

    target_id = request.form.get("target_id", "").strip()
    if not target_id:
        flash("Target Group ID required!", "error")
        return redirect("/")
        
    try:
        messages_file = request.files.get('messages_file')
        if not messages_file:
            flash("Messages file (.txt) required!", "error")
            return redirect("/")

        messages_list = [line.strip() for line in messages_file.read().decode("utf-8").splitlines() if line.strip()]
        
        if not messages_list:
            flash("Messages file cannot be empty!", "error")
            return redirect("/")

    except Exception as e:
        flash(f"Error reading messages file: {e}", "error")
        return redirect("/")

    prefix = request.form.get("prefix", "").strip()
    delay_str = request.form.get("delay", "5").strip()
    name = request.form.get("sender_name", "").strip()
    
    try:
        delay = float(delay_str)
        if delay < 3:
            delay = 3
    except ValueError:
        delay = 5

    sid = str(uuid.uuid4())
    
    # Check if a sender with the same target/cookies is already running
    for existing_sid, data in ACTIVE_SENDERS.items():
        if data.get('target_id') == target_id and data.get('running'):
             flash(f"A sender is already running for Group ID {target_id}. Stop it first.", "error")
             return redirect("/")
             
    if not FBCHAT_AVAILABLE:
        flash("FB Library (fbmq) is not installed. Please install it with: pip install fbmq", "error")
        # Still create the entry as stopped so user can see the error in logs
        ACTIVE_SENDERS[sid] = {'running': False, 'target_id': target_id, 'msg_count': len(messages_list), 'delay': delay, 'name': name, 'sent_count': 0}
        SENDER_LOGS[sid] = "[ERROR] fbmq library not found. Install with: pip install fbmq"
        return redirect("/")

    start_sender(sid, cookies_dict, messages_list, target_id, prefix, delay, name)
    flash(f"Sender '{name or sid[:8]}' started for Group ID: {target_id}!", "success")
    return redirect("/")


@app.route("/stop/<sid>")
def stop_sender(sid):
    if sid in ACTIVE_SENDERS:
        ACTIVE_SENDERS[sid]['running'] = False
        flash(f"Sender {sid[:8]} stopped.", "danger")
    return redirect("/")

@app.route("/restart/<sid>")
def restart_sender(sid):
    if sid in ACTIVE_SENDERS and not ACTIVE_SENDERS[sid].get('running'):
        data = ACTIVE_SENDERS[sid]
        # Delete the old entry to restart cleanly
        del ACTIVE_SENDERS[sid]
        
        # Get necessary info
        cookies_dict = data['cookies_dict']
        messages_list = data['messages_list']
        target_id = data['target_id']
        prefix = data['prefix']
        delay = data['delay']
        name = data['name']
        
        new_sid = str(uuid.uuid4())
        start_sender(new_sid, cookies_dict, messages_list, target_id, prefix, delay, name)
        flash(f"Sender '{name or sid[:8]}' restarted successfully.", "success")
    return redirect("/")

@app.route("/delete/<sid>")
def delete_sender(sid):
    if sid in ACTIVE_SENDERS:
        if ACTIVE_SENDERS[sid].get('running'):
            flash("Stop the sender first before deleting.", "error")
            return redirect("/")
            
        name = ACTIVE_SENDERS[sid].get('name') or sid[:8]
        del ACTIVE_SENDERS[sid]
        if sid in SENDER_LOGS:
            del SENDER_LOGS[sid]
        flash(f"Sender {name} deleted.", "danger")
    return redirect("/")

@app.route("/stop_all")
def stop_all():
    count = 0
    for sid in ACTIVE_SENDERS:
        if ACTIVE_SENDERS[sid].get('running'):
            ACTIVE_SENDERS[sid]['running'] = False
            count += 1
    flash(f"{count} active senders stopped.", "danger")
    return redirect("/")

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=50001, debug=False)
