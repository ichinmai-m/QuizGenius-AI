import os
import re
import json
import random
import google.generativeai as genai
from database.db_manager import insert_db

def generate_quiz_from_gemini(topic_or_text, difficulty, count, user_id=None, request_type="topic"):
    """
    Generate multiple choice questions using Gemini API.
    If GEMINI_API_KEY is not set or fails, falls back to an intelligent text-analyzing mock quiz generator.
    """
    api_key = os.environ.get("GEMINI_API_KEY")

    # If API key is missing or empty, trigger the Demo Mode Mock Generator
    if not api_key or api_key.strip() == "" or api_key.strip() == "your_gemini_api_key_here":
        print("INFO: GEMINI_API_KEY not provided. Analyzing text and generating questions via Demo Mode...")
        mock_quiz = analyze_text_and_generate_quiz(topic_or_text, difficulty, count)

        insert_db(
            "INSERT INTO api_logs (user_id, request_type, prompt_tokens, completion_tokens, status) VALUES (?, ?, ?, ?, ?)",
            (user_id, request_type, 0, 0, "demo_mode_success")
        )
        return mock_quiz

    genai.configure(api_key=api_key)

    prompt = f"""
You are an expert educator and quiz creator.
Analyze the following content carefully and generate high-quality educational multiple choice questions strictly based on the key facts, definitions, and concepts in the text.

Source Material / Topic:
\"\"\"
{topic_or_text}
\"\"\"

Parameters:
- Target Difficulty: {difficulty}
- Number of Questions: {count}
- Format: MCQ with exactly 4 distinct options and only 1 correct answer.
- IMPORTANT: The question field must be a concise, clear question (NOT the whole paragraph).

Return JSON only using this exact schema:
{{
  "title": "A short, engaging title for the quiz (max 5-7 words)",
  "questions": [
    {{
      "question": "A clear, specific question testing a concept from the text",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "Must exactly match one of the 4 options",
      "explanation": "Detailed explanation citing why this answer is correct based on the text."
    }}
  ]
}}
"""

    model_names = ["gemini-2.5-flash", "gemini-1.5-flash"]
    response_text = ""
    prompt_tokens = 0
    completion_tokens = 0
    success = False
    error_msg = ""

    for model_name in model_names:
        try:
            print(f"Calling Gemini API model: {model_name}...")
            model = genai.GenerativeModel(
                model_name,
                generation_config={"response_mime_type": "application/json"}
            )
            response = model.generate_content(prompt)
            response_text = response.text

            if hasattr(response, 'usage_metadata') and response.usage_metadata:
                prompt_tokens = response.usage_metadata.prompt_token_count
                completion_tokens = response.usage_metadata.candidates_token_count

            success = True
            break
        except Exception as e:
            error_msg = str(e)
            print(f"Gemini API model {model_name} error: {error_msg}")
            continue

    if not success:
        print(f"Falling back to local text analysis engine: {error_msg}")
        mock_quiz = analyze_text_and_generate_quiz(topic_or_text, difficulty, count)
        insert_db(
            "INSERT INTO api_logs (user_id, request_type, prompt_tokens, completion_tokens, status) VALUES (?, ?, ?, ?, ?)",
            (user_id, request_type, 0, 0, f"gemini_fallback: {error_msg[:100]}")
        )
        return mock_quiz

    try:
        quiz_data = json.loads(response_text)
        if "questions" not in quiz_data or not isinstance(quiz_data["questions"], list):
            raise ValueError("Invalid quiz structure returned by AI.")

        insert_db(
            "INSERT INTO api_logs (user_id, request_type, prompt_tokens, completion_tokens, status) VALUES (?, ?, ?, ?, ?)",
            (user_id, request_type, prompt_tokens, completion_tokens, "success")
        )
        return quiz_data

    except Exception as e:
        print("AI JSON parse failed, falling back to local analysis engine...")
        mock_quiz = analyze_text_and_generate_quiz(topic_or_text, difficulty, count)
        insert_db(
            "INSERT INTO api_logs (user_id, request_type, prompt_tokens, completion_tokens, status) VALUES (?, ?, ?, ?, ?)",
            (user_id, request_type, 0, 0, "parse_fallback")
        )
        return mock_quiz


def _matches_keywords(text_lower, patterns):
    """Return True if any regex pattern matches text_lower."""
    return any(re.search(pattern, text_lower) for pattern in patterns)


def _shuffle_question(question_obj, seed):
    """Return a copy of a question dict with deterministically shuffled options."""
    q = {
        "question": question_obj["question"],
        "options": list(question_obj["options"]),
        "correct_answer": question_obj["correct_answer"],
        "explanation": question_obj["explanation"],
    }
    rng = random.Random(seed)
    rng.shuffle(q["options"])
    return q


def _extract_subject(text):
    """Extract a concise, readable subject title from a topic or passage."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= 50 and not re.search(r"[.!?\n]", cleaned):
        return cleaned
    first_words = re.findall(r"[A-Za-z0-9_+#.-]+", cleaned)[:5]
    return " ".join(first_words) if first_words else "Study Material"


def _build_generic_topic_questions(subject, count, difficulty="Medium", start_index=0):
    """
    Generate up to `count` distinct, valid MCQs for any arbitrary topic without
    repeating the same question or options. Uses clear, topic-relevant study prompts.
    """
    templates = [
        (
            f"What is typically the most effective first step when learning {subject}?",
            f"Understand the core definitions, purpose, and foundational concepts of {subject}.",
            f"Memorize obscure edge cases of {subject} before learning the basics.",
            f"Skip introductory material and avoid reviewing examples of {subject}.",
            f"Assume {subject} requires no structured study or foundational background.",
            f"Starting with core definitions and foundational concepts makes advanced ideas in {subject} easier to connect."
        ),
        (
            f"Which study approach best demonstrates practical mastery of {subject}?",
            f"Applying concepts of {subject} to solve realistic problems and explaining the reasoning.",
            f"Rereading the heading of {subject} repeatedly without testing recall.",
            f"Ignoring practical examples related to {subject}.",
            f"Copying answers about {subject} without verifying why they are correct.",
            f"Active application and explanation confirm real comprehension rather than surface memorization."
        ),
        (
            f"Why are clear definitions and standard terminology important in {subject}?",
            f"They ensure accurate communication and prevent ambiguity when discussing {subject}.",
            f"They eliminate the need to understand underlying concepts in {subject}.",
            f"They make {subject} impossible to compare with related disciplines.",
            f"They replace evidence, analysis, and practical verification.",
            f"Shared terminology helps learners and practitioners communicate ideas accurately."
        ),
        (
            f"When evaluating claims or solutions related to {subject}, what should you prioritize?",
            f"Verifying accuracy against established principles, evidence, and requirements.",
            f"Accepting the first claim encountered without checking supporting reasoning.",
            f"Relying only on intuition while ignoring established facts in {subject}.",
            f"Choosing the most complex explanation regardless of correctness.",
            f"Sound evaluation relies on checking consistency with established principles and evidence."
        ),
        (
            f"How do foundational concepts in {subject} typically relate to advanced topics?",
            f"Advanced topics build directly upon and combine foundational principles.",
            f"Foundational concepts contradict everything taught at advanced levels.",
            f"Advanced topics are completely unrelated to basic ideas in {subject}.",
            f"Learning the basics prevents understanding advanced aspects of {subject}.",
            f"Complex concepts in {subject} generally extend and integrate earlier fundamentals."
        ),
        (
            f"What is a common misconception learners should avoid when studying {subject}?",
            f"Confusing memorization of isolated terms with genuine conceptual understanding.",
            f"Practicing recall through quizzes and examples reinforces learning.",
            f"Breaking {subject} into smaller subtopics can simplify study.",
            f"Reviewing mistakes helps identify gaps in knowledge of {subject}.",
            f"Knowing terms alone does not guarantee the ability to reason through problems in {subject}."
        ),
        (
            f"Which method is best for identifying your weak areas in {subject}?",
            f"Taking practice assessments and reviewing the explanations for missed questions.",
            f"Avoiding challenging subtopics of {subject} entirely.",
            f"Only studying concepts you have already mastered.",
            f"Skipping feedback after completing exercises on {subject}.",
            f"Practice testing with feedback pinpoints specific gaps so review time is focused effectively."
        ),
        (
            f"When comparing two approaches or methods within {subject}, what is the most useful criterion?",
            f"Evaluating their trade-offs, suitability for the context, and expected outcomes.",
            f"Selecting whichever approach has the longest name.",
            f"Assuming one single approach is always optimal in every possible scenario.",
            f"Ignoring constraints such as cost, complexity, or reliability.",
            f"Effective comparison depends on how well each option satisfies the context and trade-offs."
        ),
        (
            f"What role do real-world examples play in understanding {subject}?",
            f"They connect abstract principles of {subject} to concrete, observable situations.",
            f"They replace the need to learn any underlying rules of {subject}.",
            f"They make concepts strictly harder to visualize or remember.",
            f"They are only useful after completing all possible research on {subject}.",
            f"Examples bridge theory and practice, improving retention and transfer of knowledge."
        ),
        (
            f"If you encounter an unfamiliar problem involving {subject}, which strategy is most reliable?",
            f"Decompose the problem into smaller parts and map each part to known principles.",
            f"Guess randomly without analyzing the information given.",
            f"Assume the problem is unsolvable before inspecting its details.",
            f"Apply unrelated rules without checking whether they fit {subject}.",
            f"Breaking complex problems into smaller pieces makes it easier to apply relevant principles."
        ),
        (
            f"Why is reviewing incorrect answers especially valuable when practicing {subject}?",
            f"It corrects flawed mental models and prevents repeating the same mistake.",
            f"It lowers retention compared with skipping explanations.",
            f"It guarantees no further study of {subject} is ever needed.",
            f"It removes the need to understand the correct concept.",
            f"Analyzing errors highlights misunderstandings directly and strengthens future recall."
        ),
        (
            f"Which note-taking technique best supports long-term retention of {subject}?",
            f"Summarizing key ideas in your own words and linking related concepts together.",
            f"Transcribing pages verbatim without reading or organizing them.",
            f"Highlighting every single sentence equally on each page.",
            f"Keeping notes unorganized with no headings or topic labels.",
            f"Elaborating in your own words forces deeper processing and stronger memory retrieval."
        ),
        (
            f"What does strong documentation or clear explanation of {subject} usually include?",
            f"Concise structure, accurate facts, clear examples, and explicit assumptions.",
            f"Vague statements with undefined terms and missing context.",
            f"Unverified claims presented without any rationale.",
            f"Deliberately hidden key steps so readers cannot verify results.",
            f"Well-structured explanations make assumptions and reasoning transparent and verifiable."
        ),
        (
            f"How does spaced repetition benefit someone preparing for an exam on {subject}?",
            f"Reviewing {subject} at increasing intervals strengthens long-term memory recall.",
            f"Cramming all of {subject} once at the last minute maximizes long-term retention.",
            f"Spacing out review sessions erases prior understanding.",
            f"It only works if you never test yourself on the material.",
            f"Spaced review combats forgetting curves and improves retrieval accuracy over time."
        ),
        (
            f"In {subject}, what distinguishes a fundamental principle from a temporary detail?",
            f"Fundamental principles remain broadly applicable across changing contexts and cases.",
            f"Temporary details never change and apply to every domain.",
            f"Fundamental principles are never useful for solving practical problems.",
            f"There is no difference between core rules and isolated anecdotes.",
            f"Principles generalize across scenarios, whereas minor details often vary by case."
        ),
        (
            f"Which question helps test whether you truly understand a concept in {subject}?",
            f"Can I explain how it works, when to use it, and what happens if a key condition changes?",
            f"Can I recognize the chapter number where {subject} appears?",
            f"Have I glanced at the bolded words in {subject} once?",
            f"Did someone else summarize {subject} while I skipped reading it?",
            f"Testing conditions, trade-offs, and 'what-if' questions reveals deep conceptual understanding."
        ),
        (
            f"What is the best reason to organize {subject} into a concept map or outline?",
            f"It visualizes hierarchy, dependencies, and relationships between subtopics.",
            f"It hides how different parts of {subject} interact with one another.",
            f"It guarantees every subtopic is identical in importance.",
            f"It prevents adding new knowledge as you continue learning.",
            f"Visualizing structure clarifies how ideas connect and depend on one another."
        ),
        (
            f"When applying knowledge of {subject} under constraints, what is most important?",
            f"Identifying the primary requirements and selecting solutions that satisfy them reliably.",
            f"Ignoring constraints entirely to pursue an ideal theoretical scenario.",
            f"Choosing an approach solely because it is trendy.",
            f"Omitting testing or validation to save effort.",
            f"Real-world application requires balancing goals against actual constraints and verifying results."
        ),
        (
            f"What benefit does peer discussion or teaching {subject} to someone else provide?",
            f"Explaining ideas aloud exposes gaps and reinforces structured understanding.",
            f"It replaces the need to verify facts against reliable references.",
            f"It discourages clarifying confusing terms.",
            f"It reduces comprehension of core concepts.",
            f"Teaching forces you to organize and clarify ideas, revealing any fuzzy areas."
        ),
        (
            f"Which practice helps ensure consistency when studying or working on {subject}?",
            f"Following a clear checklist of core concepts, criteria, and verification steps.",
            f"Changing definitions arbitrarily between examples.",
            f"Skipping verification whenever a task looks familiar.",
            f"Relying exclusively on memory for complex multi-step processes.",
            f"Consistent criteria and verification steps reduce avoidable errors and omissions."
        ),
        (
            f"Why is context important when interpreting information about {subject}?",
            f"The same rule or observation can have different implications depending on conditions.",
            f"Context is irrelevant because identical outcomes happen in all situations.",
            f"Ignoring context always yields the most accurate answer.",
            f"Context only matters for spelling and punctuation.",
            f"Understanding surrounding conditions prevents misapplying rules to unsuitable situations."
        ),
        (
            f"When preparing a summary of {subject}, what should be kept foremost?",
            f"Core ideas, key relationships, and essential takeaways without unnecessary filler.",
            f"Minor formatting details while omitting the main concepts.",
            f"Every repetitive sentence copied without condensation.",
            f"Unrelated topics that do not inform {subject}.",
            f"A useful summary distills essential structure and takeaways clearly."
        ),
        (
            f"What indicates that a proposed solution in {subject} needs further refinement?",
            f"It fails edge cases, contains logical contradictions, or ignores key requirements.",
            f"It is easy to read and well documented.",
            f"It was checked against valid test criteria.",
            f"It clearly states its assumptions and limitations.",
            f"Edge-case failures and contradictions signal flaws that require revision."
        ),
        (
            f"How does practicing with varied question formats improve readiness in {subject}?",
            f"It builds flexible understanding rather than dependence on one wording pattern.",
            f"It weakens comprehension by introducing related perspectives.",
            f"It only helps if every question is word-for-word identical.",
            f"It removes the value of understanding underlying concepts.",
            f"Variation promotes transfer of knowledge to new and unfamiliar exam questions."
        ),
        (
            f"Why should primary or authoritative references be consulted when learning {subject}?",
            f"They provide verified, accurate information and reduce the risk of misconceptions.",
            f"Unverified rumors are generally more precise than authoritative sources.",
            f"References eliminate the need to think critically about what you read.",
            f"Outdated summaries are always more accurate than official specifications.",
            f"Checking credible references anchors learning in accurate, up-to-date information."
        ),
        (
            f"What is a practical benefit of setting small, measurable goals while studying {subject}?",
            f"It makes progress trackable and keeps study sessions focused and achievable.",
            f"It makes it impossible to tell which subtopics are complete.",
            f"It discourages finishing foundational sections first.",
            f"It prevents adjusting your study plan based on results.",
            f"Clear milestones improve focus, motivation, and feedback on progress."
        ),
        (
            f"When troubleshooting an unexpected result involving {subject}, what should come first?",
            f"Observe the exact discrepancy and form testable hypotheses based on known rules.",
            f"Change multiple unrelated factors at once without recording what changed.",
            f"Ignore the unexpected result and assume it will resolve on its own.",
            f"Skip checking inputs, assumptions, and basic prerequisites.",
            f"Systematic observation and hypothesis testing locate root causes efficiently."
        ),
        (
            f"How do standards and best practices typically help teams working with {subject}?",
            f"They improve consistency, reduce preventable errors, and streamline collaboration.",
            f"They guarantee zero effort is required for quality outcomes.",
            f"They prevent teams from adapting when requirements change.",
            f"They remove the need to review work or share knowledge.",
            f"Agreed conventions make work easier to understand, maintain, and review together."
        ),
        (
            f"Which habit best prevents forgetting previously learned material in {subject}?",
            f"Interleaving older topics with new ones during regular review sessions.",
            f"Never revisiting earlier topics after moving to the next chapter.",
            f"Focusing solely on memorizing answers for a single practice run.",
            f"Ignoring connections between earlier and newer concepts.",
            f"Interleaved review reinforces retrieval pathways across both old and new material."
        ),
        (
            f"What is the primary goal of assessing your understanding of {subject} with a quiz?",
            f"To measure comprehension, reinforce learning, and guide what to study next.",
            f"To avoid discovering which parts of {subject} need more work.",
            f"To ensure all questions are identical across attempts.",
            f"To replace reading explanations or practicing concepts.",
            f"Assessments serve as both a diagnostic tool and an active learning technique."
        ),
    ]

    results = []
    for offset in range(count):
        idx = (start_index + offset) % len(templates)
        q_text, correct, d1, d2, d3, explanation = templates[idx]
        if start_index + offset >= len(templates):
            q_text = f"[{difficulty} Review #{start_index + offset + 1}] {q_text}"
        results.append(
            _shuffle_question(
                {
                    "question": q_text,
                    "options": [correct, d1, d2, d3],
                    "correct_answer": correct,
                    "explanation": explanation,
                },
                seed=f"{subject}:{difficulty}:{idx}:{offset}",
            )
        )
    return results


def _get_domain_bank(text_lower):
    """Return (title, curated_questions) if input matches a known domain, else (None, None)."""
    # 1. COMPUTER NETWORKS
    if _matches_keywords(
        text_lower,
        [
            r"\bcomputer networks?\b",
            r"\bnetworking\b",
            r"\bosi model\b",
            r"\btcp/ip\b",
            r"\bsubnet(?:ting| mask)?\b",
            r"\bip address(?:ing)?\b",
            r"\bdns\b",
            r"\bdhcp\b",
            r"\barp\b",
            r"\blan\b",
            r"\bwan\b",
        ],
    ):
        return (
            "Quiz: Computer Networks",
            [
                {
                    "question": "Which layer of the OSI model is responsible for logical addressing and routing packets between networks?",
                    "options": [
                        "Network Layer (Layer 3)",
                        "Data Link Layer (Layer 2)",
                        "Transport Layer (Layer 4)",
                        "Physical Layer (Layer 1)",
                    ],
                    "correct_answer": "Network Layer (Layer 3)",
                    "explanation": "The Network Layer handles logical addressing (such as IP addresses) and determines the best path to forward packets across networks.",
                },
                {
                    "question": "What is the primary difference between TCP and UDP?",
                    "options": [
                        "TCP is connection-oriented and reliable, while UDP is connectionless and faster with lower overhead.",
                        "UDP guarantees ordered delivery using acknowledgments, while TCP does not.",
                        "TCP operates only on wireless networks, while UDP operates only on fiber links.",
                        "UDP encrypts all payloads by default, while TCP cannot carry encrypted data.",
                    ],
                    "correct_answer": "TCP is connection-oriented and reliable, while UDP is connectionless and faster with lower overhead.",
                    "explanation": "TCP establishes a connection (three-way handshake) and provides ordering, error recovery, and flow control, whereas UDP sends datagrams without connection setup or delivery guarantees.",
                },
                {
                    "question": "What is the main purpose of DNS (Domain Name System)?",
                    "options": [
                        "To translate human-readable domain names into IP addresses.",
                        "To assign MAC addresses dynamically to network interface cards.",
                        "To encrypt HTTP traffic between browsers and web servers.",
                        "To block unauthorized incoming TCP ports on a firewall.",
                    ],
                    "correct_answer": "To translate human-readable domain names into IP addresses.",
                    "explanation": "DNS acts like the internet's directory service, resolving domain names such as example.com to their corresponding IPv4 or IPv6 addresses.",
                },
                {
                    "question": "Which protocol automatically assigns IP addresses, subnet masks, and default gateways to devices on a network?",
                    "options": [
                        "DHCP (Dynamic Host Configuration Protocol)",
                        "SMTP (Simple Mail Transfer Protocol)",
                        "FTP (File Transfer Protocol)",
                        "ICMP (Internet Control Message Protocol)",
                    ],
                    "correct_answer": "DHCP (Dynamic Host Configuration Protocol)",
                    "explanation": "DHCP automates IP configuration for hosts joining a network, avoiding manual address assignment and reducing IP conflicts.",
                },
                {
                    "question": "What is the role of ARP (Address Resolution Protocol) in an IPv4 LAN?",
                    "options": [
                        "To resolve a known IPv4 address to its corresponding MAC (hardware) address.",
                        "To convert public IP addresses into domain names.",
                        "To split large packets into smaller application-layer messages.",
                        "To establish encrypted VPN tunnels between remote offices.",
                    ],
                    "correct_answer": "To resolve a known IPv4 address to its corresponding MAC (hardware) address.",
                    "explanation": "ARP broadcasts a request on the local subnet asking which device owns a given IPv4 address so Ethernet frames can be addressed to the right MAC address.",
                },
                {
                    "question": "Which port numbers are used by default for HTTP and HTTPS traffic, respectively?",
                    "options": [
                        "80 for HTTP and 443 for HTTPS",
                        "21 for HTTP and 22 for HTTPS",
                        "25 for HTTP and 110 for HTTPS",
                        "53 for HTTP and 123 for HTTPS",
                    ],
                    "correct_answer": "80 for HTTP and 443 for HTTPS",
                    "explanation": "Standard unencrypted HTTP uses TCP port 80, while HTTPS (HTTP over TLS/SSL) uses TCP port 443.",
                },
                {
                    "question": "What does a subnet mask determine for an IPv4 address?",
                    "options": [
                        "Which portion identifies the network and which portion identifies the host.",
                        "The physical distance between two routers on the internet.",
                        "The maximum encryption key length supported by a switch.",
                        "The DNS server used to resolve email records.",
                    ],
                    "correct_answer": "Which portion identifies the network and which portion identifies the host.",
                    "explanation": "Applying a bitwise AND between an IPv4 address and its subnet mask separates the network prefix from the host identifier.",
                },
                {
                    "question": "Which three messages make up the TCP three-way handshake used to establish a connection?",
                    "options": [
                        "SYN, SYN-ACK, ACK",
                        "GET, POST, OK",
                        "DISCOVER, OFFER, REQUEST",
                        "PING, PONG, FIN",
                    ],
                    "correct_answer": "SYN, SYN-ACK, ACK",
                    "explanation": "The client sends SYN, the server replies with SYN-ACK, and the client confirms with ACK to synchronize sequence numbers and establish a TCP connection.",
                },
                {
                    "question": "How does a network switch primarily differ from a traditional hub?",
                    "options": [
                        "A switch forwards frames only to the destination port using MAC addresses, whereas a hub broadcasts to all ports.",
                        "A hub operates at Layer 3 using routing tables, whereas a switch operates only at Layer 1.",
                        "A switch cannot connect multiple computers in the same LAN.",
                        "A hub isolates collision domains per port, whereas a switch merges all ports into one.",
                    ],
                    "correct_answer": "A switch forwards frames only to the destination port using MAC addresses, whereas a hub broadcasts to all ports.",
                    "explanation": "Switches learn MAC addresses per port (Layer 2) to reduce unnecessary traffic and give each port its own collision domain.",
                },
                {
                    "question": "Which utility relies on ICMP Echo Request and Echo Reply messages to test host reachability?",
                    "options": [
                        "ping",
                        "dig",
                        "scp",
                        "arp",
                    ],
                    "correct_answer": "ping",
                    "explanation": "The ping command sends ICMP Echo Request packets and waits for Echo Reply packets to measure reachability and round-trip time.",
                },
            ],
        )

    # 2. GIT & VERSION CONTROL
    if _matches_keywords(text_lower, [r"\bgit\b", r"\bversion control\b", r"\bgitlab\b", r"\bgithub\b", r"\brepository\b"]):
        return (
            "Quiz: Git & Distributed Version Control",
            [
                {
                    "question": "What is Git primarily used for in software development?",
                    "options": [
                        "Tracking changes in source code and coordinating work among programmers.",
                        "Compiling high-level programming code into machine binaries.",
                        "Designing graphical user interfaces and CSS styling.",
                        "Managing database tables and running SQL migrations automatically.",
                    ],
                    "correct_answer": "Tracking changes in source code and coordinating work among programmers.",
                    "explanation": "Git is a distributed version control system designed to track modifications in source code over time and facilitate team collaboration.",
                },
                {
                    "question": "Who created Git in 2005, and for what original purpose?",
                    "options": [
                        "Linus Torvalds, for development of the Linux kernel.",
                        "Guido van Rossum, for managing Python libraries.",
                        "James Gosling, for building the Java Virtual Machine.",
                        "Brendan Eich, for JavaScript browser integration.",
                    ],
                    "correct_answer": "Linus Torvalds, for development of the Linux kernel.",
                    "explanation": "Linus Torvalds developed Git in 2005 to support the decentralized development of the Linux operating system kernel.",
                },
                {
                    "question": "What does it mean that Git is a 'distributed' version control system?",
                    "options": [
                        "Every developer has a complete local copy of the entire repository and its history.",
                        "Code files can only be accessed when connected to a central master server.",
                        "The code is automatically deployed to multiple cloud servers simultaneously.",
                        "Only the project administrator can create commits and branches.",
                    ],
                    "correct_answer": "Every developer has a complete local copy of the entire repository and its history.",
                    "explanation": "In a distributed system like Git, every developer's working copy contains the complete history of all changes, enabling offline work and redundancy.",
                },
                {
                    "question": "Which of the following are popular web-based hosting platforms for Git repositories?",
                    "options": [
                        "GitHub, GitLab, and Bitbucket",
                        "Apache, Nginx, and IIS",
                        "MySQL, PostgreSQL, and SQLite",
                        "Docker, Kubernetes, and Podman",
                    ],
                    "correct_answer": "GitHub, GitLab, and Bitbucket",
                    "explanation": "GitHub, GitLab, and Bitbucket are widely used remote platforms for hosting, reviewing, and managing Git repositories.",
                },
                {
                    "question": "Which Git command stages modified files so they are included in the next commit?",
                    "options": [
                        "git add",
                        "git push",
                        "git clone",
                        "git log",
                    ],
                    "correct_answer": "git add",
                    "explanation": "`git add` moves changes from the working directory into the staging area (index) before committing them with `git commit`.",
                },
                {
                    "question": "What is the purpose of creating a separate branch in Git?",
                    "options": [
                        "To develop features or fixes in isolation without modifying the main branch.",
                        "To permanently delete previous commit history.",
                        "To compress binary assets inside the repository.",
                        "To disable version tracking for all files in the project.",
                    ],
                    "correct_answer": "To develop features or fixes in isolation without modifying the main branch.",
                    "explanation": "Branches let developers work on changes independently and merge them back once reviewed and tested.",
                },
                {
                    "question": "How does `git fetch` differ from `git pull`?",
                    "options": [
                        "`git fetch` downloads remote changes without merging, whereas `git pull` fetches and merges (or rebases) them.",
                        "`git pull` only shows commit history without contacting the remote.",
                        "`git fetch` deletes local uncommitted changes automatically.",
                        "`git pull` pushes local commits to the remote server.",
                    ],
                    "correct_answer": "`git fetch` downloads remote changes without merging, whereas `git pull` fetches and merges (or rebases) them.",
                    "explanation": "`git fetch` safely updates remote-tracking branches so you can inspect changes before integrating them.",
                },
                {
                    "question": "What is the primary purpose of a `.gitignore` file?",
                    "options": [
                        "To tell Git which untracked files or directories should not be staged or committed.",
                        "To encrypt secrets stored inside committed files.",
                        "To reverse the most recent commit on the remote branch.",
                        "To merge two conflicting branches automatically.",
                    ],
                    "correct_answer": "To tell Git which untracked files or directories should not be staged or committed.",
                    "explanation": "`.gitignore` keeps generated artifacts, dependencies, and local environment files out of version control.",
                },
            ],
        )

    # 3. JAVASCRIPT & REACT
    if _matches_keywords(text_lower, [r"\bjavascript\b", r"\breact\b", r"\bnode\.?js\b", r"\basync/await\b", r"\bclosures?\b"]):
        return (
            "Quiz: JavaScript Core Concepts",
            [
                {
                    "question": "What is the purpose of the Array.prototype.map() method in JavaScript?",
                    "options": [
                        "To create a new array populated with the results of calling a function on each element.",
                        "To modify each element of the original array in place.",
                        "To filter elements that meet a specific condition.",
                        "To sort the array elements in ascending order.",
                    ],
                    "correct_answer": "To create a new array populated with the results of calling a function on each element.",
                    "explanation": "The map() method creates a new array without mutating the original array by applying the callback function to each item.",
                },
                {
                    "question": "What is a closure in JavaScript?",
                    "options": [
                        "A function that retains access to its outer lexical scope even after the outer function has executed.",
                        "A method used to close open network sockets.",
                        "A syntax error caused by unclosed curly brackets.",
                        "A function that cannot return any values.",
                    ],
                    "correct_answer": "A function that retains access to its outer lexical scope even after the outer function has executed.",
                    "explanation": "Closures give functions access to variables from an enclosing parent scope even after the parent scope has closed.",
                },
                {
                    "question": "How do 'let' and 'const' differ from 'var' in JavaScript variable declaration?",
                    "options": [
                        "'let' and 'const' are block-scoped, whereas 'var' is function-scoped.",
                        "'var' is block-scoped, whereas 'let' and 'const' are globally scoped.",
                        "'const' variables can be freely reassigned at any time.",
                        "'let' variables cannot be updated inside loops.",
                    ],
                    "correct_answer": "'let' and 'const' are block-scoped, whereas 'var' is function-scoped.",
                    "explanation": "ES6 introduced 'let' and 'const' to provide block scoping, avoiding variable hoisting issues associated with 'var'.",
                },
                {
                    "question": "What does a JavaScript Promise represent?",
                    "options": [
                        "The eventual completion or failure of an asynchronous operation and its resulting value.",
                        "A guaranteed synchronous execution of background threads.",
                        "An encryption certificate for HTTPS requests.",
                        "A strict typing rule enforced by the JavaScript engine.",
                    ],
                    "correct_answer": "The eventual completion or failure of an asynchronous operation and its resulting value.",
                    "explanation": "Promises represent asynchronous operations, transitioning from 'pending' to either 'fulfilled' or 'rejected'.",
                },
                {
                    "question": "What is the difference between '==' and '===' operators in JavaScript?",
                    "options": [
                        "'==' performs type coercion before comparison, whereas '===' strictly compares both value and type.",
                        "'===' performs type coercion, whereas '==' checks strictly.",
                        "They perform identically in all modern browsers.",
                        "'===' is only valid for comparing string literals.",
                    ],
                    "correct_answer": "'==' performs type coercion before comparison, whereas '===' strictly compares both value and type.",
                    "explanation": "Triple equals (===) enforces strict equality without converting operands across differing types.",
                },
                {
                    "question": "In JavaScript, what does `async` before a function declaration ensure?",
                    "options": [
                        "The function always returns a Promise.",
                        "The function executes on a separate GPU core.",
                        "All loops inside the function run in parallel automatically.",
                        "Exceptions thrown inside the function are silently discarded.",
                    ],
                    "correct_answer": "The function always returns a Promise.",
                    "explanation": "An `async` function wraps its return value in a resolved Promise and allows using `await` inside its body.",
                },
            ],
        )

    # 4. PYTHON
    if _matches_keywords(text_lower, [r"\bpython\b", r"\bdjango\b", r"\bflask\b", r"\bfastapi\b"]):
        return (
            "Quiz: Python Programming",
            [
                {
                    "question": "What is a list comprehension in Python?",
                    "options": [
                        "A concise syntax to generate lists from existing iterables.",
                        "A built-in method to calculate the memory size of lists.",
                        "A tool for compressing data before saving to disk.",
                        "An exception raised when list indexes exceed bounds.",
                    ],
                    "correct_answer": "A concise syntax to generate lists from existing iterables.",
                    "explanation": "List comprehensions provide a readable, concise approach to creating new lists from sequences.",
                },
                {
                    "question": "What is the primary difference between a List and a Tuple in Python?",
                    "options": [
                        "Lists are mutable (can be changed), while tuples are immutable (read-only).",
                        "Tuples are mutable, while lists are immutable.",
                        "Lists can only contain numbers, while tuples can contain strings.",
                        "Tuples execute much slower than lists.",
                    ],
                    "correct_answer": "Lists are mutable (can be changed), while tuples are immutable (read-only).",
                    "explanation": "Tuples cannot be altered once created, making them suitable for fixed, hashable sequences.",
                },
                {
                    "question": "What is the role of the '__init__' method in a Python class?",
                    "options": [
                        "It initializes attributes on a newly created object instance.",
                        "It terminates and removes class instances from memory.",
                        "It imports required modules when the class is defined.",
                        "It restricts all methods in the class to private access.",
                    ],
                    "correct_answer": "It initializes attributes on a newly created object instance.",
                    "explanation": "The `__init__` method is called automatically after a new instance is created to set up its initial state.",
                },
                {
                    "question": "What does the 'yield' keyword do inside a Python function?",
                    "options": [
                        "Turns the function into a generator that produces values lazily on demand.",
                        "Terminates program execution immediately.",
                        "Prevents the function from accepting arguments.",
                        "Forces asynchronous execution on a separate thread.",
                    ],
                    "correct_answer": "Turns the function into a generator that produces values lazily on demand.",
                    "explanation": "`yield` pauses function execution and returns a value while preserving local state for the next iteration.",
                },
                {
                    "question": "Why are virtual environments (e.g., `venv`) recommended in Python projects?",
                    "options": [
                        "To isolate project dependencies and versions from the global Python installation.",
                        "To compile Python scripts directly into native C executables.",
                        "To bypass syntax checking at runtime.",
                        "To encrypt source code files automatically.",
                    ],
                    "correct_answer": "To isolate project dependencies and versions from the global Python installation.",
                    "explanation": "Virtual environments prevent version conflicts across different projects on the same machine.",
                },
                {
                    "question": "What does a `with` statement guarantee when opening a file in Python?",
                    "options": [
                        "The file is closed automatically when exiting the block, even if an error occurs.",
                        "The entire file is permanently backed up to the cloud.",
                        "The file becomes read-only on the operating system.",
                        "Exceptions inside the block are ignored without closing the file.",
                    ],
                    "correct_answer": "The file is closed automatically when exiting the block, even if an error occurs.",
                    "explanation": "The `with` context manager invokes `__exit__`, ensuring deterministic cleanup of resources like file handles.",
                },
            ],
        )

    # 5. DATABASES & SQL
    if _matches_keywords(text_lower, [r"\bdatabases?\b", r"\bdbms\b", r"\bsql\b", r"\bmysql\b", r"\bpostgresql\b", r"\bsqlite\b"]):
        return (
            "Quiz: Databases & SQL",
            [
                {
                    "question": "What do the letters in the database ACID properties stand for?",
                    "options": [
                        "Atomicity, Consistency, Isolation, Durability",
                        "Availability, Concurrency, Integrity, Distribution",
                        "Access, Compression, Indexing, Delivery",
                        "Allocation, Caching, Isolation, Duplication",
                    ],
                    "correct_answer": "Atomicity, Consistency, Isolation, Durability",
                    "explanation": "ACID guarantees ensure database transactions remain reliable even in the presence of errors or crashes.",
                },
                {
                    "question": "What is the primary purpose of a foreign key in a relational database?",
                    "options": [
                        "To enforce referential integrity by linking a column to a primary or unique key in another table.",
                        "To encrypt sensitive text columns automatically.",
                        "To sort query output in descending alphabetical order.",
                        "To duplicate an entire table for faster backups.",
                    ],
                    "correct_answer": "To enforce referential integrity by linking a column to a primary or unique key in another table.",
                    "explanation": "Foreign keys maintain valid relationships between tables and can trigger cascading updates or deletes.",
                },
                {
                    "question": "Which SQL JOIN returns only rows that have matching values in both tables?",
                    "options": [
                        "INNER JOIN",
                        "LEFT OUTER JOIN",
                        "RIGHT OUTER JOIN",
                        "CROSS JOIN",
                    ],
                    "correct_answer": "INNER JOIN",
                    "explanation": "An INNER JOIN excludes unmatched rows and returns only pairs satisfying the join condition.",
                },
                {
                    "question": "What is the main goal of database normalization?",
                    "options": [
                        "To reduce data redundancy and prevent update, insert, and delete anomalies.",
                        "To combine every entity into a single massive table.",
                        "To remove all primary keys from relational schemas.",
                        "To disable SQL transaction logging.",
                    ],
                    "correct_answer": "To reduce data redundancy and prevent update, insert, and delete anomalies.",
                    "explanation": "Normalization organizes attributes across related tables to preserve consistency and minimize duplication.",
                },
                {
                    "question": "What is the primary trade-off of adding indexes to a database table?",
                    "options": [
                        "Read queries become faster, while writes require extra overhead to maintain the index.",
                        "Writes become instantaneous while SELECT queries fail.",
                        "Indexes delete duplicate rows automatically without constraints.",
                        "Indexes reduce disk storage to zero.",
                    ],
                    "correct_answer": "Read queries become faster, while writes require extra overhead to maintain the index.",
                    "explanation": "Indexes speed up lookups and filtering but consume storage and must be updated on INSERT, UPDATE, and DELETE operations.",
                },
            ],
        )

    # 6. OPERATING SYSTEMS
    if _matches_keywords(text_lower, [r"\boperating systems?\b", r"\bdeadlocks?\b", r"\bvirtual memory\b", r"\bcpu scheduling\b", r"\bthreads?\b"]):
        return (
            "Quiz: Operating Systems",
            [
                {
                    "question": "How does a thread differ from a process in an operating system?",
                    "options": [
                        "Threads within the same process share memory space, whereas processes have isolated memory spaces.",
                        "Processes cannot contain more than one instruction.",
                        "Threads always require separate physical CPUs to exist.",
                        "Processes share the same call stack automatically.",
                    ],
                    "correct_answer": "Threads within the same process share memory space, whereas processes have isolated memory spaces.",
                    "explanation": "Threads are lightweight execution units sharing the parent process's address space, making communication faster than IPC between processes.",
                },
                {
                    "question": "Which set of four conditions must all hold simultaneously for a deadlock to occur?",
                    "options": [
                        "Mutual exclusion, hold and wait, no preemption, and circular wait",
                        "Paging, swapping, thrashing, and starvation",
                        "Interrupt, trap, context switch, and boot",
                        "Cache hit, cache miss, dirty bit, and write-back",
                    ],
                    "correct_answer": "Mutual exclusion, hold and wait, no preemption, and circular wait",
                    "explanation": "These are the four Coffman conditions; breaking any one of them prevents deadlocks.",
                },
                {
                    "question": "What is the primary purpose of virtual memory?",
                    "options": [
                        "To give each process an isolated, larger apparent address space mapped onto physical RAM and disk.",
                        "To permanently replace CPU registers with hard drive sectors.",
                        "To prevent programs from reading files on disk.",
                        "To eliminate the need for an operating system kernel.",
                    ],
                    "correct_answer": "To give each process an isolated, larger apparent address space mapped onto physical RAM and disk.",
                    "explanation": "Virtual memory supports memory protection and allows running programs whose combined memory exceeds physical RAM.",
                },
                {
                    "question": "What happens during a CPU context switch?",
                    "options": [
                        "The OS saves the current process's state and loads another process's saved state.",
                        "The computer restarts the BIOS firmware.",
                        "All running processes are terminated and deleted from RAM.",
                        "The disk controller formats temporary swap files.",
                    ],
                    "correct_answer": "The OS saves the current process's state and loads another process's saved state.",
                    "explanation": "Context switching saves registers and program counter state into the Process Control Block so multitasking can resume cleanly.",
                },
                {
                    "question": "What is 'thrashing' in a virtual memory system?",
                    "options": [
                        "Excessive paging activity where the system spends more time swapping pages than executing instructions.",
                        "Compiling source files simultaneously on multiple threads.",
                        "Defragmenting a solid-state drive during idle time.",
                        "Encrypting swap space at boot time.",
                    ],
                    "correct_answer": "Excessive paging activity where the system spends more time swapping pages than executing instructions.",
                    "explanation": "Thrashing occurs when working sets exceed available RAM, causing constant page faults and severe slowdown.",
                },
            ],
        )

    # 7. DATA STRUCTURES & ALGORITHMS
    if _matches_keywords(text_lower, [r"\bdata structures?\b", r"\balgorithms?\b", r"\bbig[- ]o\b", r"\bbinary search\b", r"\bhash table\b", r"\blinked list\b"]):
        return (
            "Quiz: Data Structures & Algorithms",
            [
                {
                    "question": "What is the worst-case time complexity of binary search on a sorted array of size n?",
                    "options": [
                        "O(log n)",
                        "O(n)",
                        "O(n log n)",
                        "O(1)",
                    ],
                    "correct_answer": "O(log n)",
                    "explanation": "Binary search halves the remaining search interval on every comparison, yielding logarithmic worst-case time.",
                },
                {
                    "question": "Which ordering principle does a Stack data structure follow?",
                    "options": [
                        "LIFO (Last In, First Out)",
                        "FIFO (First In, First Out)",
                        "Priority Order",
                        "Random Access Order",
                    ],
                    "correct_answer": "LIFO (Last In, First Out)",
                    "explanation": "The most recently pushed item is the first item popped from a stack.",
                },
                {
                    "question": "Which data structure is typically used to implement Breadth-First Search (BFS) on a graph?",
                    "options": [
                        "Queue",
                        "Stack",
                        "Disjoint Set",
                        "Trie",
                    ],
                    "correct_answer": "Queue",
                    "explanation": "A FIFO queue ensures vertices are visited level by level in order of distance from the starting node.",
                },
                {
                    "question": "What is the average-case lookup time complexity of a well-designed hash table?",
                    "options": [
                        "O(1)",
                        "O(log n)",
                        "O(n)",
                        "O(n^2)",
                    ],
                    "correct_answer": "O(1)",
                    "explanation": "With a good hash function and low load factor, hash tables locate keys in constant time on average.",
                },
                {
                    "question": "What is the worst-case time complexity of Merge Sort?",
                    "options": [
                        "O(n log n)",
                        "O(n^2)",
                        "O(log n)",
                        "O(n)",
                    ],
                    "correct_answer": "O(n log n)",
                    "explanation": "Merge Sort always divides the array in half and merges linearly across log n levels, guaranteeing O(n log n) time.",
                },
            ],
        )

    return None, None


def analyze_text_and_generate_quiz(raw_text, difficulty, count):
    """
    Generate distinct, realistic MCQs locally for Demo Mode without repeating
    the same question or options. Supports curated domain banks, natural-language
    sentence extraction, and distinct topic-parameterized study prompts.
    """
    text = raw_text.strip()
    text_lower = text.lower()
    count = max(1, int(count))

    # 1. Check specialized curated domain banks
    domain_title, domain_questions = _get_domain_bank(text_lower)
    if domain_questions:
        return assemble_quiz(domain_title, domain_questions, count, difficulty=difficulty)

    # 2. General natural language text parser for longer study notes/documents
    subject = _extract_subject(text)
    title = f"Quiz: {subject.title()}"
    sentences = []
    seen_sentences = set()
    for raw_s in re.split(r"[.\n!?]+", text):
        cleaned = re.sub(r"\s+", " ", raw_s).strip()
        key = cleaned.lower()
        if len(cleaned) > 20 and key not in seen_sentences:
            seen_sentences.add(key)
            sentences.append(cleaned)

    stem_templates = [
        f"According to the provided material, which statement is accurate regarding {subject}?",
        f"Which point is supported by the study text about {subject}?",
        f"What detail from the passage best describes {subject}?",
        f"Based on the notes provided, which conclusion fits {subject}?",
        f"Which of the following reflects information stated about {subject}?",
    ]
    distractor_pool = [
        "The material states that this concept should never be applied in practice.",
        "The text claims it has no relationship to any real-world workflow.",
        "The passage explicitly forbids studying or verifying this topic.",
        "The notes indicate this idea was completely disproven without exceptions.",
        "The material states it operates randomly without rules or structure.",
        "The text describes it as irrelevant to understanding the subject.",
    ]

    questions = []
    for i, s in enumerate(sentences[:count]):
        words = s.split()
        correct_opt = s if len(s) <= 110 else (" ".join(words[:18]) + "...")
        rng = random.Random(f"sent:{i}:{s}")
        distractors = rng.sample(distractor_pool, 3)
        q_text = stem_templates[i % len(stem_templates)]
        if i >= len(stem_templates):
            q_text = f"In point {i + 1} of the material, {q_text[0].lower()}{q_text[1:]}"

        questions.append(
            _shuffle_question(
                {
                    "question": q_text,
                    "options": [correct_opt] + distractors,
                    "correct_answer": correct_opt,
                    "explanation": f"As stated directly in the text: \"{s[:140]}\"",
                },
                seed=f"opt:{i}:{s}",
            )
        )

    # 3. Backfill any remaining slots with distinct, topic-relevant questions (never duplicates)
    if len(questions) < count:
        remaining = count - len(questions)
        questions.extend(
            _build_generic_topic_questions(
                subject,
                remaining,
                difficulty=difficulty,
                start_index=len(questions),
            )
        )

    return {
        "title": title,
        "questions": questions[:count],
    }


def assemble_quiz(title, curated_list, count, difficulty="Medium"):
    """
    Build a quiz of length `count` from a curated question pool with shuffled options.
    If `count` exceeds the pool size, top up with distinct topic-relevant prompts
    instead of duplicating existing questions.
    """
    count = max(1, int(count))
    selected = []
    for i, q in enumerate(curated_list[:count]):
        selected.append(_shuffle_question(q, seed=f"{title}:{difficulty}:{i}"))

    if len(selected) < count:
        subject = title.replace("Quiz:", "").strip() or "this topic"
        selected.extend(
            _build_generic_topic_questions(
                subject,
                count - len(selected),
                difficulty=difficulty,
                start_index=0,
            )
        )

    return {
        "title": title,
        "questions": selected[:count],
    }
