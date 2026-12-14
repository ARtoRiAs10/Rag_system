Feature: Retrieval augmented question answering
  As a user of the knowledge base
  I want to ask questions over ingested documents
  So that answers are grounded in retrieved text with citations

  Scenario: Answer cites the ingested source
    Given a document about retrieval augmented generation
    When I ask "how does retrieval work?"
    Then the answer cites that document as a source

  Scenario: Unknown questions get an honest no-context answer
    Given a document about retrieval augmented generation
    When I ask "how do I bake sourdough bread?"
    Then the answer says there is no relevant context

  Scenario: Unauthenticated requests are rejected
    Given a document about retrieval augmented generation
    When an anonymous client lists documents
    Then the response is 401
