from fastapi import FastAPI

app = FastAPI(title='Job Tracker API')


@app.get('/')
def welcome():
    return {'message': 'Welcome to the Job Tracker API'}


@app.get('/health')
def health():
    return {'status': 'Okay'}
