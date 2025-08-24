from django.db import models

class Student(models.Model):
    roll_no = models.CharField(max_length=20, unique=True)
    password = models.CharField(max_length=50)
    has_voted = models.BooleanField(default=False)

    def __str__(self):
        return self.roll_no

class Teacher(models.Model):
    name = models.CharField(max_length=100, unique=True)
    password = models.CharField(max_length=50)
    has_voted = models.BooleanField(default=False)

    def __str__(self):
        return self.name

class Post(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Candidate(models.Model):
    name = models.CharField(max_length=100)
    post = models.ForeignKey(Post, on_delete=models.CASCADE)
    votes = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.name} - {self.post.name}"
