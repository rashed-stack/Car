# Fixed memory book for the evaluation

The evaluation builds its system prompt with the application's own `compose_system_prompt` (review I-3).
The product puts an excerpt of the memory book into that prompt (places and preferences; people notes
stay out, review B19). These three files are the memory book every evaluation run uses, so the prompt is
the same from run to run and its sha256 is recorded in each result. They describe an ordinary household
and were written without reading any held-out scenario.
