### This is a log of my decisions/approach to solve this assignment

- my inital thought is to use dspy (haven't used it before) it felt like a perfect choice for this problem as we required structured output

- with some thinking i fixed a approch of classifying the schema input into (simple, moderate, complex)

```
Simple: ≤ 3 nesting levels, ≤ 50 objects, ≤ 200 literals, prompt < 6 K tokens.

Moderate: 4–5 levels, ≤ 100 objects, ≤ 400 literals, prompt < 100 K tokens.

Complex: > 5 levels, > 100 objects, > 400 literals, prompt > 100 K tokens
```

### todo

[x] Implement a simple version that checks scehma complexity and for simple schema just pass the schema and data to the model.

- a simple version is ready now
