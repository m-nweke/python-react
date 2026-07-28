from app import create_app

app = create_app()

if __name__ == "__main__":
    # No explicit debug flag: DEBUG comes from the environment-specific config,
    # so `python wsgi.py` under FLASK_ENV=production cannot open the debugger.
    app.run()
