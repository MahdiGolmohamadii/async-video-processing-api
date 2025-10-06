from fastapi import FastAPI



app = FastAPI()


@app.get('/root')
async def get_root():
    return{'oh': 'we live!'}