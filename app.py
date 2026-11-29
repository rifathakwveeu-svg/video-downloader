from flask import Flask, request, jsonify, render_template_string
import yt_dlp
import os

app = Flask(__name__)

# ওয়েবসাইটের সম্পূর্ণ ডিজাইন (HTML, CSS, JS)
HTML_PAGE = """
<!DOCTYPE html>
<html lang="bn">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ভিডিও ডাউনলোডার - YouTube ও TikTok</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        body {
            background: linear-gradient(135deg, #0f172a, #1e293b);
            color: #f8fafc;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 30px 15px;
        }
        .container {
            max-width: 600px;
            width: 100%;
            background: #1e293b;
            padding: 25px;
            border-radius: 16px;
            box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
            border: 1px solid #334155;
            text-align: center;
        }
        h1 { font-size: 26px; margin-bottom: 8px; color: #38bdf8; }
        p.subtitle { color: #94a3b8; margin-bottom: 22px; font-size: 14px; }
        
        .input-group {
            display: flex;
            flex-direction: column;
            gap: 10px;
            margin-bottom: 20px;
        }
        .input-box {
            display: flex;
            gap: 8px;
        }
        input[type="text"] {
            flex: 1;
            padding: 14px;
            border-radius: 8px;
            border: 1px solid #475569;
            background: #0f172a;
            color: white;
            font-size: 15px;
            outline: none;
        }
        input[type="text"]:focus { border-color: #38bdf8; }
        
        .btn-paste {
            padding: 0 15px;
            background: #334155;
            color: #f8fafc;
            border: none;
            border-radius: 8px;
            font-size: 14px;
            cursor: pointer;
        }
        button.btn-primary {
            width: 100%;
            padding: 14px;
            background: #0284c7;
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            transition: 0.3s;
        }
        button.btn-primary:hover { background: #0369a1; }
        button.btn-primary:disabled { background: #475569; cursor: not-allowed; }

        .loader {
            display: none;
            margin: 20px auto;
            border: 4px solid #334155;
            border-top: 4px solid #38bdf8;
            border-radius: 50%;
            width: 38px;
            height: 38px;
            animation: spin 1s linear infinite;
        }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }

        .error-msg {
            color: #f87171;
            background: rgba(248, 113, 113, 0.1);
            padding: 12px;
            border-radius: 8px;
            margin-top: 15px;
            font-size: 14px;
            display: none;
        }

        .result-card {
            display: none;
            margin-top: 22px;
            background: #0f172a;
            padding: 18px;
            border-radius: 12px;
            border: 1px solid #334155;
            text-align: left;
        }
        .video-info {
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
            gap: 12px;
            margin-bottom: 18px;
        }
        .video-info img {
            width: 100%;
            max-height: 200px;
            object-fit: cover;
            border-radius: 8px;
        }
        .video-title { font-size: 15px; font-weight: 600; line-height: 1.4; }
        .badge {
            display: inline-block;
            background: #38bdf8;
            color: #0f172a;
            font-size: 12px;
            font-weight: bold;
            padding: 2px 10px;
            border-radius: 4px;
            margin-bottom: 5px;
        }
        .download-list { display: flex; flex-direction: column; gap: 10px; }
        .download-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #1e293b;
            padding: 12px 14px;
            border-radius: 8px;
            font-size: 14px;
        }
        .btn-download {
            background: #10b981;
            color: white;
            text-decoration: none;
            padding: 8px 14px;
            border-radius: 6px;
            font-size: 14px;
            font-weight: bold;
        }
        .btn-download:hover { background: #059669; }
    </style>
</head>
<body>

<div class="container">
    <h1>ভিডিও ডাউনলোডার</h1>
    <p class="subtitle">YouTube ও TikTok লিংক পেস্ট করে ভিডিও ডাউনলোড করুন</p>

    <div class="input-group">
        <div class="input-box">
            <input type="text" id="videoUrl" placeholder="ভিডিওর লিংক এখানে দিন...">
            <button class="btn-paste" onclick="pasteLink()">Paste</button>
        </div>
        <button class="btn-primary" id="fetchBtn" onclick="fetchVideo()">সার্চ করুন</button>
    </div>

    <div class="loader" id="loader"></div>
    <div class="error-msg" id="errorMsg"></div>

    <div class="result-card" id="resultCard">
        <div class="video-info">
            <img id="thumbImg" src="" alt="Thumbnail">
            <div>
                <span class="badge" id="platformBadge">Video</span>
                <div class="video-title" id="videoTitle">ভিডিও টাইটেল</div>
            </div>
        </div>
        <div class="download-list" id="downloadList"></div>
    </div>
</div>

<script>
    async function pasteLink() {
        try {
            const text = await navigator.clipboard.readText();
            document.getElementById('videoUrl').value = text;
        } catch (err) {
            alert("ব্রাউজার থেকে পেস্ট করার অনুমতি নেই, দয়া করে বক্সে চেপে ধরে Paste করুন।");
        }
    }

    async function fetchVideo() {
        const urlInput = document.getElementById('videoUrl').value.trim();
        const loader = document.getElementById('loader');
        const errorMsg = document.getElementById('errorMsg');
        const resultCard = document.getElementById('resultCard');
        const fetchBtn = document.getElementById('fetchBtn');

        if (!urlInput) {
            showError("অনুগ্রহ করে একটি ভিডিওর লিংক দিন!");
            return;
        }

        errorMsg.style.display = 'none';
        resultCard.style.display = 'none';
        loader.style.display = 'block';
        fetchBtn.disabled = true;

        try {
            const response = await fetch('/api/info', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: urlInput })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "কিছু একটা সমস্যা হয়েছে!");
            }

            document.getElementById('thumbImg').src = data.thumbnail;
            document.getElementById('videoTitle').innerText = data.title;
            document.getElementById('platformBadge').innerText = data.platform;

            const downloadList = document.getElementById('downloadList');
            downloadList.innerHTML = '';

            if (data.formats.length === 0) {
                showError("এই ভিডিওটির জন্য কোনো ডাউনলোড ফরম্যাট পাওয়া যায়নি।");
            } else {
                data.formats.forEach(format => {
                    const item = document.createElement('div');
                    item.className = 'download-item';
                    item.innerHTML = `
                        <span>কোয়ালিটি: <strong>${format.quality} (${format.ext.toUpperCase()})</strong></span>
                        <a href="${format.url}" target="_blank" download class="btn-download">ডাউনলোড</a>
                    `;
                    downloadList.appendChild(item);
                });
                resultCard.style.display = 'block';
            }

        } catch (err) {
            showError(err.message || "সার্ভারের সাথে সংযোগ করা যাচ্ছে না।");
        } finally {
            loader.style.display = 'none';
            fetchBtn.disabled = false;
        }
    }

    function showError(msg) {
        const errorMsg = document.getElementById('errorMsg');
        errorMsg.innerText = msg;
        errorMsg.style.display = 'block';
    }
</script>

</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(HTML_PAGE)

@app.route('/api/info', methods=['POST'])
def get_video_info():
    data = request.get_json()
    url = data.get('url')

    if not url:
        return jsonify({'error': 'দয়া করে একটি সঠিক ভিডিও লিংক দিন।'}), 400

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'format': 'best[ext=mp4]/best',
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            title = info.get('title', 'Video')
            thumbnail = info.get('thumbnail', '')
            extractor = info.get('extractor_key', 'Video')
            formats_list = []

            for f in info.get('formats', []):
                if f.get('vcodec') != 'none' and f.get('acodec') != 'none' and f.get('ext') == 'mp4':
                    resolution = f.get('format_note') or f"{f.get('height')}p" if f.get('height') else 'HD'
                    formats_list.append({
                        'quality': resolution,
                        'ext': f.get('ext'),
                        'url': f.get('url')
                    })

            if not formats_list and info.get('url'):
                formats_list.append({
                    'quality': 'HD (No Watermark)',
                    'ext': 'mp4',
                    'url': info.get('url')
                })

            unique_formats = []
            seen_qualities = set()
            for item in reversed(formats_list):
                if item['quality'] not in seen_qualities:
                    unique_formats.append(item)
                    seen_qualities.add(item['quality'])

            return jsonify({
                'title': title,
                'thumbnail': thumbnail,
                'platform': extractor,
                'formats': unique_formats[:4]
            })

    except Exception as e:
        return jsonify({'error': 'ভিডিওটি খুঁজে পাওয়া যায়নি বা লিংকটি প্রাইভেট।'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)from flask import Flask, request, jsonify, render_template_string
import yt_dlp
import os

app = Flask(__name__)

# ওয়েবসাইটের সম্পূর্ণ ডিজাইন (HTML, CSS, JS)
HTML_PAGE = """
<!DOCTYPE html>
<html lang="bn">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ভিডিও ডাউনলোডার - YouTube ও TikTok</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        body {
            background: linear-gradient(135deg, #0f172a, #1e293b);
            color: #f8fafc;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 30px 15px;
        }
        .container {
            max-width: 600px;
            width: 100%;
            background: #1e293b;
            padding: 25px;
            border-radius: 16px;
            box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
            border: 1px solid #334155;
            text-align: center;
        }
        h1 { font-size: 26px; margin-bottom: 8px; color: #38bdf8; }
        p.subtitle { color: #94a3b8; margin-bottom: 22px; font-size: 14px; }
        
        .input-group {
            display: flex;
            flex-direction: column;
            gap: 10px;
            margin-bottom: 20px;
        }
        .input-box {
            display: flex;
            gap: 8px;
        }
        input[type="text"] {
            flex: 1;
            padding: 14px;
            border-radius: 8px;
            border: 1px solid #475569;
            background: #0f172a;
            color: white;
            font-size: 15px;
            outline: none;
        }
        input[type="text"]:focus { border-color: #38bdf8; }
        
        .btn-paste {
            padding: 0 15px;
            background: #334155;
            color: #f8fafc;
            border: none;
            border-radius: 8px;
            font-size: 14px;
            cursor: pointer;
        }
        button.btn-primary {
            width: 100%;
            padding: 14px;
            background: #0284c7;
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            transition: 0.3s;
        }
        button.btn-primary:hover { background: #0369a1; }
        button.btn-primary:disabled { background: #475569; cursor: not-allowed; }

        .loader {
            display: none;
            margin: 20px auto;
            border: 4px solid #334155;
            border-top: 4px solid #38bdf8;
            border-radius: 50%;
            width: 38px;
            height: 38px;
            animation: spin 1s linear infinite;
        }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }

        .error-msg {
            color: #f87171;
            background: rgba(248, 113, 113, 0.1);
            padding: 12px;
            border-radius: 8px;
            margin-top: 15px;
            font-size: 14px;
            display: none;
        }

        .result-card {
            display: none;
            margin-top: 22px;
            background: #0f172a;
            padding: 18px;
            border-radius: 12px;
            border: 1px solid #334155;
            text-align: left;
        }
        .video-info {
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
            gap: 12px;
            margin-bottom: 18px;
        }
        .video-info img {
            width: 100%;
            max-height: 200px;
            object-fit: cover;
            border-radius: 8px;
        }
        .video-title { font-size: 15px; font-weight: 600; line-height: 1.4; }
        .badge {
            display: inline-block;
            background: #38bdf8;
            color: #0f172a;
            font-size: 12px;
            font-weight: bold;
            padding: 2px 10px;
            border-radius: 4px;
            margin-bottom: 5px;
        }
        .download-list { display: flex; flex-direction: column; gap: 10px; }
        .download-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #1e293b;
            padding: 12px 14px;
            border-radius: 8px;
            font-size: 14px;
        }
        .btn-download {
            background: #10b981;
            color: white;
            text-decoration: none;
            padding: 8px 14px;
            border-radius: 6px;
            font-size: 14px;
            font-weight: bold;
        }
        .btn-download:hover { background: #059669; }
    </style>
</head>
<body>

<div class="container">
    <h1>ভিডিও ডাউনলোডার</h1>
    <p class="subtitle">YouTube ও TikTok লিংক পেস্ট করে ভিডিও ডাউনলোড করুন</p>

    <div class="input-group">
        <div class="input-box">
            <input type="text" id="videoUrl" placeholder="ভিডিওর লিংক এখানে দিন...">
            <button class="btn-paste" onclick="pasteLink()">Paste</button>
        </div>
        <button class="btn-primary" id="fetchBtn" onclick="fetchVideo()">সার্চ করুন</button>
    </div>

    <div class="loader" id="loader"></div>
    <div class="error-msg" id="errorMsg"></div>

    <div class="result-card" id="resultCard">
        <div class="video-info">
            <img id="thumbImg" src="" alt="Thumbnail">
            <div>
                <span class="badge" id="platformBadge">Video</span>
                <div class="video-title" id="videoTitle">ভিডিও টাইটেল</div>
            </div>
        </div>
        <div class="download-list" id="downloadList"></div>
    </div>
</div>

<script>
    async function pasteLink() {
        try {
            const text = await navigator.clipboard.readText();
            document.getElementById('videoUrl').value = text;
        } catch (err) {
            alert("ব্রাউজার থেকে পেস্ট করার অনুমতি নেই, দয়া করে বক্সে চেপে ধরে Paste করুন।");
        }
    }

    async function fetchVideo() {
        const urlInput = document.getElementById('videoUrl').value.trim();
        const loader = document.getElementById('loader');
        const errorMsg = document.getElementById('errorMsg');
        const resultCard = document.getElementById('resultCard');
        const fetchBtn = document.getElementById('fetchBtn');

        if (!urlInput) {
            showError("অনুগ্রহ করে একটি ভিডিওর লিংক দিন!");
            return;
        }

        errorMsg.style.display = 'none';
        resultCard.style.display = 'none';
        loader.style.display = 'block';
        fetchBtn.disabled = true;

        try {
            const response = await fetch('/api/info', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: urlInput })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "কিছু একটা সমস্যা হয়েছে!");
            }

            document.getElementById('thumbImg').src = data.thumbnail;
            document.getElementById('videoTitle').innerText = data.title;
            document.getElementById('platformBadge').innerText = data.platform;

            const downloadList = document.getElementById('downloadList');
            downloadList.innerHTML = '';

            if (data.formats.length === 0) {
                showError("এই ভিডিওটির জন্য কোনো ডাউনলোড ফরম্যাট পাওয়া যায়নি।");
            } else {
                data.formats.forEach(format => {
                    const item = document.createElement('div');
                    item.className = 'download-item';
                    item.innerHTML = `
                        <span>কোয়ালিটি: <strong>${format.quality} (${format.ext.toUpperCase()})</strong></span>
                        <a href="${format.url}" target="_blank" download class="btn-download">ডাউনলোড</a>
                    `;
                    downloadList.appendChild(item);
                });
                resultCard.style.display = 'block';
            }

        } catch (err) {
            showError(err.message || "সার্ভারের সাথে সংযোগ করা যাচ্ছে না।");
        } finally {
            loader.style.display = 'none';
            fetchBtn.disabled = false;
        }
    }

    function showError(msg) {
        const errorMsg = document.getElementById('errorMsg');
        errorMsg.innerText = msg;
        errorMsg.style.display = 'block';
    }
</script>

</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(HTML_PAGE)

@app.route('/api/info', methods=['POST'])
def get_video_info():
    data = request.get_json()
    url = data.get('url')

    if not url:
        return jsonify({'error': 'দয়া করে একটি সঠিক ভিডিও লিংক দিন।'}), 400

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'format': 'best[ext=mp4]/best',
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            title = info.get('title', 'Video')
            thumbnail = info.get('thumbnail', '')
            extractor = info.get('extractor_key', 'Video')
            formats_list = []

            for f in info.get('formats', []):
                if f.get('vcodec') != 'none' and f.get('acodec') != 'none' and f.get('ext') == 'mp4':
                    resolution = f.get('format_note') or f"{f.get('height')}p" if f.get('height') else 'HD'
                    formats_list.append({
                        'quality': resolution,
                        'ext': f.get('ext'),
                        'url': f.get('url')
                    })

            if not formats_list and info.get('url'):
                formats_list.append({
                    'quality': 'HD (No Watermark)',
                    'ext': 'mp4',
                    'url': info.get('url')
                })

            unique_formats = []
            seen_qualities = set()
            for item in reversed(formats_list):
                if item['quality'] not in seen_qualities:
                    unique_formats.append(item)
                    seen_qualities.add(item['quality'])

            return jsonify({
                'title': title,
                'thumbnail': thumbnail,
                'platform': extractor,
                'formats': unique_formats[:4]
            })

    except Exception as e:
        return jsonify({'error': 'ভিডিওটি খুঁজে পাওয়া যায়নি বা লিংকটি প্রাইভেট।'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
