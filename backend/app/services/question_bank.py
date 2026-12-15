from typing import Any

# Structured interview question bank across all required domains, types, and difficulties.
TECHNICAL_BANK: dict[str, dict[str, list[dict[str, Any]]]] = {
    "Python": {
        "beginner": [
            {
                "topic": "Data Model & Mutability",
                "question_text": "Explain the difference between mutable and immutable types in Python, and why mutable default arguments can cause bugs.",
                "expected_concepts": ["mutable", "immutable", "list", "tuple", "default argument", "function definition", "shared state"],
            },
            {
                "topic": "Iterators & Generators",
                "question_text": "How do Python generators work, and when should you prefer `yield` over returning a full list?",
                "expected_concepts": ["yield", "lazy evaluation", "memory efficiency", "iterator", "next", "streaming"],
            },
            {
                "topic": "Decorators & Scope",
                "question_text": "What is a Python decorator, and how does `functools.wraps` preserve function metadata?",
                "expected_concepts": ["higher-order function", "closure", "wrapper", "functools.wraps", "metadata"],
            },
        ],
        "intermediate": [
            {
                "topic": "Concurrency & GIL",
                "question_text": "Explain Python's Global Interpreter Lock (GIL) and how you choose between `threading`, `multiprocessing`, and `asyncio`.",
                "expected_concepts": ["gil", "cpu-bound", "io-bound", "multiprocessing", "asyncio", "event loop", "threads"],
            },
            {
                "topic": "Memory Management",
                "question_text": "How does Python's garbage collector work alongside reference counting to reclaim cyclic references?",
                "expected_concepts": ["reference counting", "cyclic reference", "generational gc", "sys.getrefcount", "weakref"],
            },
            {
                "topic": "Context Managers",
                "question_text": "How do context managers work internally via `__enter__` and `__exit__`, and how does `contextlib` simplify them?",
                "expected_concepts": ["__enter__", "__exit__", "resource cleanup", "exception handling", "contextlib"],
            },
        ],
        "advanced": [
            {
                "topic": "AsyncIO Internals",
                "question_text": "Describe how an `asyncio` event loop schedules coroutines, handles backpressure, and avoids blocking the loop with synchronous I/O.",
                "expected_concepts": ["event loop", "coroutine", "awaitable", "run_in_executor", "backpressure", "non-blocking"],
            },
            {
                "topic": "Descriptors & Metaclasses",
                "question_text": "Explain Python's descriptor protocol (`__get__`, `__set__`) and how frameworks like SQLAlchemy or Pydantic leverage it.",
                "expected_concepts": ["descriptor", "__get__", "__set__", "data descriptor", "attribute lookup", "metaclass"],
            },
        ],
    },
    "Java": {
        "beginner": [
            {
                "topic": "OOP & Polymorphism",
                "question_text": "Compare abstract classes and interfaces in Java, including default methods introduced in Java 8.",
                "expected_concepts": ["abstract class", "interface", "multiple inheritance", "default method", "polymorphism"],
            },
            {
                "topic": "Collections",
                "question_text": "Explain how `HashMap` works internally in Java and why `equals()` and `hashCode()` must stay consistent.",
                "expected_concepts": ["bucket", "hashcode", "equals", "collision", "linked list", "red-black tree"],
            },
        ],
        "intermediate": [
            {
                "topic": "JVM Memory & GC",
                "question_text": "Explain the JVM heap generations (Young, Old) and how modern collectors like G1GC minimize stop-the-world pauses.",
                "expected_concepts": ["young generation", "eden", "old generation", "stop-the-world", "g1gc", "garbage collection"],
            },
            {
                "topic": "Concurrency",
                "question_text": "Compare `synchronized`, `ReentrantLock`, and `volatile` in Java concurrency.",
                "expected_concepts": ["mutual exclusion", "memory visibility", "happens-before", "volatile", "reentrantlock", "deadlock"],
            },
        ],
        "advanced": [
            {
                "topic": "Virtual Threads & Tuning",
                "question_text": "How do Java Virtual Threads (Project Loom) differ from platform threads, and what causes carrier thread pinning?",
                "expected_concepts": ["virtual threads", "carrier thread", "pinning", "synchronized", "blocking io", "scalability"],
            },
            {
                "topic": "Classloading & JMM",
                "question_text": "Describe the Java Memory Model's happens-before guarantees and how instruction reordering affects lock-free code.",
                "expected_concepts": ["java memory model", "happens-before", "reordering", "cas", "atomic", "memory barrier"],
            },
        ],
    },
    "SQL": {
        "beginner": [
            {
                "topic": "Joins & Normalization",
                "question_text": "Explain the difference between `INNER JOIN`, `LEFT JOIN`, and `CROSS JOIN`, and when normalization helps avoid anomalies.",
                "expected_concepts": ["inner join", "left join", "null", "foreign key", "normalization", "update anomaly"],
            },
            {
                "topic": "Aggregations",
                "question_text": "What is the difference between `WHERE` and `HAVING` in SQL query execution order?",
                "expected_concepts": ["where", "having", "group by", "aggregate", "execution order", "filter"],
            },
        ],
        "intermediate": [
            {
                "topic": "Indexing & Query Plans",
                "question_text": "How does a B-tree index speed up lookups, and why does column order matter in a composite index?",
                "expected_concepts": ["b-tree", "composite index", "leftmost prefix", "selectivity", "sequential scan", "explain analyze"],
            },
            {
                "topic": "Window Functions",
                "question_text": "Explain how `ROW_NUMBER()`, `RANK()`, and `DENSE_RANK()` behave on tied rows using `PARTITION BY`.",
                "expected_concepts": ["window function", "partition by", "order by", "tie", "row_number", "dense_rank"],
            },
        ],
        "advanced": [
            {
                "topic": "Transactions & Isolation",
                "question_text": "Compare PostgreSQL transaction isolation levels (`Read Committed`, `Repeatable Read`, `Serializable`) and MVCC.",
                "expected_concepts": ["mvcc", "read committed", "repeatable read", "serializable", "phantom read", "write skew"],
            },
            {
                "topic": "Query Optimization",
                "question_text": "How would you diagnose and fix a slow PostgreSQL query experiencing lock contention and N+1 queries?",
                "expected_concepts": ["explain analyze", "lock contention", "deadlock", "n+1", "join", "batching", "index"],
            },
        ],
    },
    "Data Structures and Algorithms": {
        "beginner": [
            {
                "topic": "Complexity & Hash Tables",
                "question_text": "Explain Big-O time and space complexity for searching in a sorted array versus a hash table.",
                "expected_concepts": ["o(log n)", "o(1)", "binary search", "hash table", "collision", "worst case"],
            },
            {
                "topic": "Stacks & Queues",
                "question_text": "How can you implement a queue using two stacks, and what is the amortized time complexity?",
                "expected_concepts": ["stack", "queue", "fifo", "lifo", "amortized", "o(1)"],
            },
        ],
        "intermediate": [
            {
                "topic": "Graphs & Shortest Paths",
                "question_text": "Compare Breadth-First Search (BFS) and Dijkstra's algorithm for finding shortest paths in graphs.",
                "expected_concepts": ["bfs", "dijkstra", "unweighted", "weighted", "priority queue", "non-negative weights"],
            },
            {
                "topic": "Dynamic Programming",
                "question_text": "How do you identify when a problem suits Dynamic Programming, and compare memoization vs tabulation?",
                "expected_concepts": ["overlapping subproblems", "optimal substructure", "memoization", "tabulation", "state transition"],
            },
        ],
        "advanced": [
            {
                "topic": "Tries & Sliding Window",
                "question_text": "Design an autocomplete system using a Trie and analyze its memory trade-offs against a ternary search tree or sorted array.",
                "expected_concepts": ["trie", "prefix", "time complexity", "memory overhead", "dfs", "ranking"],
            },
            {
                "topic": "Union-Find & Cycles",
                "question_text": "Explain Disjoint Set Union (Union-Find) with path compression and union by rank, and its role in Kruskal's MST.",
                "expected_concepts": ["union-find", "path compression", "union by rank", "inverse ackermann", "kruskal", "cycle detection"],
            },
        ],
    },
    "Machine Learning": {
        "beginner": [
            {
                "topic": "Bias-Variance Tradeoff",
                "question_text": "Explain overfitting and underfitting in terms of the bias-variance tradeoff, and list ways to mitigate overfitting.",
                "expected_concepts": ["bias", "variance", "overfitting", "underfitting", "regularization", "cross-validation"],
            },
            {
                "topic": "Evaluation Metrics",
                "question_text": "Why is accuracy misleading on imbalanced classification datasets, and when should you use Precision, Recall, or PR-AUC?",
                "expected_concepts": ["class imbalance", "precision", "recall", "f1 score", "false positive", "false negative", "pr-auc"],
            },
        ],
        "intermediate": [
            {
                "topic": "NLP & Embeddings",
                "question_text": "How do Sentence Transformers produce dense vector representations, and why is cosine similarity effective for semantic search?",
                "expected_concepts": ["transformer", "siamese network", "mean pooling", "dense embedding", "cosine similarity", "semantic"],
            },
            {
                "topic": "Gradient Boosting",
                "question_text": "Compare Random Forest (bagging) and Gradient Boosted Trees (boosting) in terms of bias, variance, and training parallelism.",
                "expected_concepts": ["bagging", "boosting", "residual", "sequential", "parallel", "variance", "bias"],
            },
        ],
        "advanced": [
            {
                "topic": "ML Production Systems",
                "question_text": "How do you detect data drift and concept drift in a deployed ML pipeline, and design safe model rollback?",
                "expected_concepts": ["data drift", "concept drift", "monitoring", "feature distribution", "canary", "shadow deployment", "rollback"],
            },
            {
                "topic": "LLM Evaluation & Guardrails",
                "question_text": "How do you prevent hallucinations and ensure deterministic schema compliance when integrating LLMs into scoring pipelines?",
                "expected_concepts": ["structured output", "pydantic", "validation", "deterministic fallback", "prompting", "rubric"],
            },
        ],
    },
    "Backend Development": {
        "beginner": [
            {
                "topic": "REST API Design",
                "question_text": "Explain idempotency in HTTP methods (`GET`, `PUT`, `POST`, `DELETE`) and how proper status codes improve API reliability.",
                "expected_concepts": ["idempotent", "put", "post", "status code", "201", "202", "404"],
            },
            {
                "topic": "Authentication",
                "question_text": "How does JWT authentication work, and why should passwords be hashed with Argon2 or bcrypt rather than SHA-256?",
                "expected_concepts": ["jwt", "signature", "stateless", "argon2", "bcrypt", "salt", "brute force"],
            },
        ],
        "intermediate": [
            {
                "topic": "Event-Driven Architecture",
                "question_text": "Compare Apache Kafka and Redis Streams for event distribution and background job queues in a backend service.",
                "expected_concepts": ["kafka", "redis streams", "consumer group", "offset", "xack", "dead-letter", "partition"],
            },
            {
                "topic": "Caching & Rate Limiting",
                "question_text": "Explain cache-aside vs write-through caching strategies and how sliding-window rate limiting protects APIs.",
                "expected_concepts": ["cache-aside", "ttl", "invalidation", "thundering herd", "rate limit", "sliding window"],
            },
        ],
        "advanced": [
            {
                "topic": "Distributed Reliability",
                "question_text": "Design an asynchronous audio ingestion and ML evaluation pipeline with at-least-once delivery, idempotency, retries, and a dead-letter queue.",
                "expected_concepts": ["async", "idempotency", "unique constraint", "exponential backoff", "dead-letter queue", "circuit breaker"],
            },
            {
                "topic": "Kubernetes Scaling",
                "question_text": "How do liveness/readiness probes and Horizontal Pod Autoscalers (HPA) keep microservices resilient under spiky ML workloads?",
                "expected_concepts": ["liveness", "readiness", "hpa", "graceful shutdown", "resource limits", "queue depth"],
            },
        ],
    },
    "Computer Science Fundamentals": {
        "beginner": [
            {
                "topic": "Operating Systems",
                "question_text": "Explain the difference between a process and a thread, including memory sharing and context-switching overhead.",
                "expected_concepts": ["process", "thread", "address space", "shared memory", "context switch", "stack"],
            },
            {
                "topic": "Networking",
                "question_text": "Walk through what happens during a TCP three-way handshake and how TLS adds encryption on top.",
                "expected_concepts": ["syn", "syn-ack", "ack", "tls", "certificate", "key exchange"],
            },
        ],
        "intermediate": [
            {
                "topic": "Virtual Memory & Deadlocks",
                "question_text": "Explain the four Coffman conditions for deadlock and how operating systems detect or prevent them.",
                "expected_concepts": ["mutual exclusion", "hold and wait", "no preemption", "circular wait", "lock ordering"],
            },
            {
                "topic": "CAP & Consistency",
                "question_text": "Explain the CAP theorem and trade-offs between strong consistency and eventual consistency in distributed systems.",
                "expected_concepts": ["consistency", "availability", "partition tolerance", "eventual consistency", "quorum"],
            },
        ],
        "advanced": [
            {
                "topic": "Consensus & Storage Engines",
                "question_text": "Compare B-Tree storage engines with Log-Structured Merge-trees (LSM-trees) for write-heavy vs read-heavy workloads.",
                "expected_concepts": ["b-tree", "lsm-tree", "write amplification", "compaction", "memtable", "sstable"],
            },
            {
                "topic": "Concurrency Primitives",
                "question_text": "How do mutexes, semaphores, and condition variables differ, and how can priority inversion happen?",
                "expected_concepts": ["mutex", "semaphore", "condition variable", "priority inversion", "spurious wakeup"],
            },
        ],
    },
}

BEHAVIORAL_BANK: dict[str, list[dict[str, Any]]] = {
    "hr": [
        {
            "topic": "Motivation & Role Alignment",
            "question_text": "Walk me through a project you built end-to-end and why your engineering decisions mattered for the end user.",
            "expected_concepts": ["situation", "task", "action", "result", "trade-off", "impact"],
        },
        {
            "topic": "Growth Mindset",
            "question_text": "Tell me about critical technical feedback you received from a mentor or code review and how you acted on it.",
            "expected_concepts": ["situation", "feedback", "action", "improvement", "result"],
        },
        {
            "topic": "Prioritization",
            "question_text": "Describe a time you had tight deadlines across multiple deliverables. How did you prioritize and communicate risks?",
            "expected_concepts": ["situation", "prioritization", "communication", "action", "result"],
        },
    ],
    "behavioral": [
        {
            "topic": "Debugging Under Pressure",
            "question_text": "Tell me about a challenging production or integration bug you debugged. How did you isolate root cause and prevent recurrence?",
            "expected_concepts": ["situation", "task", "root cause", "action", "metrics", "result"],
        },
        {
            "topic": "Conflict & Collaboration",
            "question_text": "Describe a technical disagreement with a teammate over architecture or implementation. How did you reach resolution?",
            "expected_concepts": ["situation", "perspectives", "data-driven", "action", "outcome"],
        },
        {
            "topic": "Ownership & Initiative",
            "question_text": "Share an example where you identified a performance bottleneck or reliability gap before it caused an outage.",
            "expected_concepts": ["situation", "task", "action", "monitoring", "result"],
        },
        {
            "topic": "Failure & Recovery",
            "question_text": "Tell me about a time an architectural choice did not go as planned. What did you learn and change afterward?",
            "expected_concepts": ["situation", "mistake", "mitigation", "action", "lesson", "result"],
        },
    ],
}


def generate_initial_questions(
    interview_type: str,
    difficulty: str,
    domain: str,
    num_questions: int,
) -> list[dict[str, Any]]:
    """Select an ordered, non-repeating set of interview questions matching parameters."""
    itype = interview_type.lower()
    diff = difficulty.lower()

    domain_map = TECHNICAL_BANK.get(domain) or TECHNICAL_BANK["Backend Development"]
    tech_pool: list[dict[str, Any]] = []
    # Prioritize requested difficulty, then adjacent levels if more questions requested
    diff_order = [diff] + [d for d in ("intermediate", "beginner", "advanced") if d != diff]
    for d in diff_order:
        for item in domain_map.get(d, []):
            tech_pool.append({**item, "category": "technical", "difficulty": d})

    hr_pool = [{**item, "category": "hr", "difficulty": diff} for item in BEHAVIORAL_BANK["hr"]]
    beh_pool = [{**item, "category": "behavioral", "difficulty": diff} for item in BEHAVIORAL_BANK["behavioral"]]

    selected: list[dict[str, Any]] = []
    if itype == "technical":
        candidates = tech_pool
    elif itype == "hr":
        candidates = hr_pool + beh_pool
    elif itype == "behavioral":
        candidates = beh_pool + hr_pool
    else:  # mixed
        candidates = []
        max_len = max(len(tech_pool), len(beh_pool), len(hr_pool))
        for i in range(max_len):
            if i < len(tech_pool):
                candidates.append(tech_pool[i])
            if i < len(beh_pool):
                candidates.append(beh_pool[i])
            if i < len(hr_pool):
                candidates.append(hr_pool[i])

    seen_texts: set[str] = set()
    for q in candidates:
        if q["question_text"] not in seen_texts:
            seen_texts.add(q["question_text"])
            selected.append(q)
        if len(selected) >= num_questions:
            break

    # If num_questions exceeds domain pool, pull complementary questions from CS Fundamentals / Backend
    if len(selected) < num_questions:
        fallback_domains = ["Backend Development", "Computer Science Fundamentals", "Data Structures and Algorithms"]
        for fb_domain in fallback_domains:
            for d in diff_order:
                for item in TECHNICAL_BANK.get(fb_domain, {}).get(d, []):
                    if item["question_text"] not in seen_texts:
                        seen_texts.add(item["question_text"])
                        selected.append({**item, "category": "technical", "difficulty": d})
                    if len(selected) >= num_questions:
                        return selected
    return selected
