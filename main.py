
import uvicorn


## This errors sometimes cause when the server is change it is restarted and session_tokens get reset


    
if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        log_level="debug",
        reload=True,
    )

