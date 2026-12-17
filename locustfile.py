from locust import HttpUser, task, between

class QuickBiteCustomer(HttpUser):
    wait_time = between(1, 3)

    @task
    def visit_homepage(self):
        self.client.get("/")