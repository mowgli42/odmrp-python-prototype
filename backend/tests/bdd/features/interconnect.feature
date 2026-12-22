Feature: Satellite interconnect between multicast domains
  Gateway nodes relay only filter-allowed multicast data across a satellite
  link. Each domain keeps its own ODMRP mesh.

  Scenario: Allowed group is injected into the remote domain
    Given the sat-mesh scenario is loaded
    When the scenario runs through the relay window
    Then node 5 receives the demo message from node 0
    And gateway 3 records an ingress relay for group demo

  Scenario: Denied group stays inside the originating domain
    Given the sat-mesh scenario is loaded
    When the scenario runs through the relay window
    Then node 2 receives the local message
    And node 4 does not receive the local message
    And gateway 2 records an egress filter drop for group local
