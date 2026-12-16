# Temporal context for retrieval over personal notes

## 1 Introduction

Personal note collections grow over years, and a question about a project often has an answer that changed over time.

## 2 Related work

Prior work on temporal retrieval focuses on news and web archives [@campos2014survey].

## 3 Methods

We evaluated three open models on 200 questions over a personal Obsidian vault, with and without note creation time in the prompt.

## 4 Results

In this section, we will now turn our attention to the results that we obtained from the various experiments that were described in the previous section. It is important to note that there are a number of interesting findings, some of which were expected and some of which were somewhat surprising to us. We present them in what follows, organized in a way that we hope makes them easy to follow.

### 4.1 Creation time in the prompt

Adding the creation time to the prompt did not change answer accuracy for any of the three models.

### 4.2 Filtering by creation time

Filtering retrieved notes by creation time raised accuracy by 9 points.
