from __future__ import annotations
import os
from interfaces.web.app import app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8285))
    print(f"🚀 Starting JobDesSemSearch Web App on http://0.0.0.0:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)

