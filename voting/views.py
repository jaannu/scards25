from django.shortcuts import render, redirect
from .forms import LoginForm
from .models import Student, Teacher, Post, Candidate
from django.contrib import messages

def login_view(request):
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']

            student = Student.objects.filter(roll_no=username, password=password).first()
            teacher = Teacher.objects.filter(name=username, password=password).first()

            if student:
                if student.has_voted:
                    messages.error(request, "You have already voted!")
                else:
                    request.session['user_type'] = 'student'
                    request.session['user_id'] = student.id
                    return redirect('vote')
            elif teacher:
                if teacher.has_voted:
                    messages.error(request, "You have already voted!")
                else:
                    request.session['user_type'] = 'teacher'
                    request.session['user_id'] = teacher.id
                    return redirect('vote')
            else:
                messages.error(request, "Invalid credentials!")
    else:
        form = LoginForm()

    return render(request, "voting/login.html", {"form": form})

def vote_view(request):
    posts = Post.objects.all()
    candidates_by_post = {post: Candidate.objects.filter(post=post) for post in posts}

    if request.method == "POST":
        user_type = request.session.get('user_type')
        user_id = request.session.get('user_id')

        votes_cast = request.POST
        for post in posts:
            candidate_id = votes_cast.get(str(post.id))
            if candidate_id:
                candidate = Candidate.objects.get(id=candidate_id)
                if user_type == 'teacher':
                    candidate.votes += 5
                else:
                    candidate.votes += 1
                candidate.save()

        if user_type == 'student':
            student = Student.objects.get(id=user_id)
            student.has_voted = True
            student.save()
        else:
            teacher = Teacher.objects.get(id=user_id)
            teacher.has_voted = True
            teacher.save()

        return redirect('voted')

    return render(request, "voting/vote.html", {"candidates_by_post": candidates_by_post})

def voted_view(request):
    return render(request, "voting/voted.html")
