from locust import HttpUser, task
class U(HttpUser):
    host='http://localhost'
    @task
    def t(self): self.client.get('/')
