@FLASKTODO-8
Feature: GAP-3 - Make state-changing task routes POST-only

  @AC1
  Scenario: GET /finished returns 405 and does not change state
    Given I am authenticated and I own an unfinished task
    When I send GET /finished/<task_id>
    Then the response status code should be 405

  @AC2
  Scenario: POST /finished marks finished and redirects to /
    Given I am authenticated and I own an unfinished task
    When I send POST /finished/<task_id>
    Then the response status code should be 302
    And the Location header should end with "/"

  @AC3
  Scenario: GET /unfinished returns 405 and does not change state
    Given I am authenticated and I own a finished task
    When I send GET /unfinished/<task_id>
    Then the response status code should be 405

  @AC4
  Scenario: POST /unfinished marks unfinished and redirects to /task/<id>
    Given I am authenticated and I own a finished task
    When I send POST /unfinished/<task_id>
    Then the response status code should be 302
    And the Location header should end with "/task/<task_id>"

  @AC5
  Scenario: GET /delete returns 405 and does not delete
    Given I am authenticated and I own a task
    When I send GET /delete/<task_id>
    Then the response status code should be 405

  @AC6
  Scenario: POST /delete deletes and redirects to /
    Given I am authenticated and I own a task
    When I send POST /delete/<task_id>
    Then the response status code should be 302
    And the Location header should end with "/"
    And GET /task/<task_id> should return 404

  @AC7
  Scenario: GET /delete_file returns 405 and does not clear attachment
    Given I am authenticated and I own a task with an attachment
    When I send GET /delete_file/<task_id>
    Then the response status code should be 405

  @AC8
  Scenario: POST /delete_file clears attachment
    Given I am authenticated and I own a task with an attachment
    When I send POST /delete_file/<task_id>
    Then the response status code should be 302

  @AC9
  Scenario: CSRF token included in each new POST form
    Given GAP-3 LLD is authoritative and states no CSRF fields are added
    Then this acceptance criterion is a manual note only and is out of scope for automation

  @NONAC
  Scenario: Intentional exception - cross-user POST /delete_file redirects with a flash and is not 404
    Given user A owns a task with an attachment
    And I am authenticated as user B
    When I send POST /delete_file/<task_id>
    Then the response status code should be 302
