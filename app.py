import streamlit as st
from google import genai
from google.genai import types
from PIL import Image

# ★モデル設定（エラーが出る場合はGoogle AI Studioの正確なAPIモデルIDに書き換えてください）
MODEL_NAME = "gemini-4-hydrogen"

st.set_page_config(page_title="愉海亭みやじま クチコミ返信ツール", page_icon="🌊")

st.markdown("""
<style>
    .stApp { background-color: #F8F9FA; font-family: 'Yu Gothic', '游ゴシック', sans-serif; }
    h1 { color: #2C3E50; font-weight: 600; font-size: 26px !important; padding-bottom: 10px; border-bottom: 2px solid #E0E0E0; margin-bottom: 30px; }
    .stTextArea textarea { background-color: #FFFFFF; border: 1px solid #E0E0E0; border-radius: 8px; padding: 15px; font-size: 15px; box-shadow: 0 2px 4px rgba(0,0,0,0.02); }
    div[role="radiogroup"] { background-color: #FFFFFF; padding: 15px 20px; border: 1px solid #E0E0E0; border-radius: 8px; }
    [data-testid="stFileUploadDropzone"] { background-color: #FFFFFF; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.02); }
    [data-testid="stForm"] { background-color: transparent; border: none; padding: 0; }
    .stButton>button { background-color: #2C3E50; color: white; border-radius: 8px; padding: 10px 24px; font-weight: bold; border: none; box-shadow: 0 4px 6px rgba(0,0,0,0.1); width: 100%; margin-top: 5px; }
    .stButton>button:hover { background-color: #1A252F; box-shadow: 0 6px 8px rgba(0,0,0,0.15); transform: translateY(-2px); }
</style>
""", unsafe_allow_html=True)

st.title("🌊 愉海亭みやじま 専用クチコミ返信ツール")
st.caption("クチコミを貼り付けるか、画像をアップロードすると、当館の情報に基づいた返信文を自動生成します。")

api_key = st.secrets.get("GEMINI_API_KEY", "")
if not api_key: api_key = st.sidebar.text_input("Gemini API Key", type="password")

with st.form("review_form"):
    review_text = st.text_area("お客様からのクチコミ本文（テキスト）：", height=150)
    
    uploaded_file = st.file_uploader("クチコミの画像（スクリーンショット）を「コピーして貼り付け」または\n「ドラッグ＆ドロップ」", type=["png", "jpg", "jpeg"])
    st.caption("⚠️ **ご注意**：AIが文字を視覚的に解析するため、画像の読み取りはテキスト入力よりも生成に時間がかかります。")
    
    tone = st.radio("返信の方向性：", ["標準（丁寧・誠実）", "感謝強調（高評価向け）", "お詫び・改善強調（低評価向け）"], horizontal=True)
    
    st.caption("💡 **ヒント**：入力後にキーボードの **Ctrl ＋ Enter**（Macは ⌘ ＋ Enter）を押すことでも生成をスタートできます。")
    submitted = st.form_submit_button("返信文を生成する", type="primary")

if submitted:
    if not api_key: st.error("APIキーが設定されていません。")
    elif not review_text and not uploaded_file: st.warning("クチコミ本文を入力するか、画像をアップロードしてください。")
    else:
        try:
            client = genai.Client(api_key=api_key)
            if review_text:
                review_length = len(review_text)
                target_length = int(review_length * 1.5)
                length_rule = f"\n5. 【重要】返信文は元のクチコミの約1.5倍（約{target_length}文字）のボリュームになるようしっかり肉付けして作成してください。" if review_length <= 700 else "\n5. 【重要】長文のため簡潔に要点をまとめて作成してください。"
            else:
                length_rule = "\n5. 【重要】画像から読み取ったクチコミ本文の文字数を把握し、その約1.5倍のボリュームになるようしっかり肉付けして作成してください。"

            system_prompt = f"""あなたは「愉海亭みやじま」のWeb担当者です。以下の情報を踏まえて返信を作成してください。
【愉海亭みやじまの基本情報】
・立地：山形県・湯野浜温泉。日本海の雄大な景色と「日本の夕陽百選」に選ばれた夕日が強み。
・お風呂：日本海を見渡す展望大浴場や露天風呂。
・食事：庄内浜の新鮮な海の幸、旬の食材を使用した会席料理。
・客室：海の景色を楽しめる寛ぎの和空間。
・接客方針：付かず離れずの心地よく温かいおもてなし。
・クレーム対応：「設備の古さ」歴史をご理解いただきつつ清掃徹底を約束。「食事やサービスの不備」誠心誠意お詫びし改善姿勢を示す。
【返信作成ルール】
1. トーン: {tone}
2. 誠実な謝罪と改善姿勢、または感謝を示す。
3. 丁寧な「です・ます調」で作成。
4. 返信文章のみを出力。{length_rule}
5. 最後に改行して「湯野浜温泉 愉海亭みやじま」と記名する。"""

            ai_contents = [system_prompt]
            if review_text: ai_contents.append(f"クチコミ本文:\n{review_text}")
            if uploaded_file:
                img = Image.open(uploaded_file)
                img.thumbnail((1024, 1024))  # ★画像を自動で軽量化
                ai_contents.extend(["以下の画像を読み取って返信を作成してください：", img])

            with st.spinner("作成中..."):
                response_stream = client.models.generate_content_stream(
                    model=MODEL_NAME,
                    contents=ai_contents,
                    config=types.GenerateContentConfig(
                        thinking_config=types.ThinkingConfig(thinking_budget=0)  # ★思考時間をオフにして高速化
                    )
                )
                placeholder = st.empty()
                full_response = ""
                for chunk in response_stream:
                    if chunk.text:
                        full_response += chunk.text
                        placeholder.markdown(full_response + "▌")
                placeholder.empty()
            st.success("完了しました！")
            st.text_area("生成された返信文", full_response, height=300)
        except Exception as e:
            error_msg = str(e).lower()
            if "503" in error_msg or "high demand" in error_msg:
                st.error("⚠️ 現在、AIのサーバーが混み合っています。数秒〜1分ほど待ってから、もう一度お試しください。")
            elif "429" in error_msg or "quota" in error_msg:
                st.error("⚠️ 短時間の利用制限にかかりました。1分ほど待ってから再度お試しください。")
            else:
                st.error(f"⚠️ エラーが発生しました。時間を置いてお試しください。（詳細: {e}）")
