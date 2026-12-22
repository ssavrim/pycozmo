
PyCozmo Architecture
====================


Overview
--------

PyCozmo is designed as a multithreaded library.

It is organized in three layers with each higher layer building on the ones below it: 
- low-level connection layer
- client or SDK layer
- application layer

Each layer provides it's own API and can be used independently.

The following diagram illustrates the library architecture.

```
                                                                             ^
                                                                             |
                    +-----------------------------------------+              |
                    |                                         |              |
                    |                  Brain                  |              |
                    |                                         |              |
                    |                                         |              |
                    +-----+--------------+--------------+-----+              |
                          ^              |              ^                    |
                          |              |              |                    |
     +-----------+  +-----+-----+        |              |                    |  Application
     |           |  |           |        |              |                    |  Layer
     | Heartbeat |  |  Reaction |        |              |                    |
     |  Thread   |  |   Thread  |        |              |                    |
     |           |  |           |        |              |                    |
     +-----+-----+  +-----+-----+        |              |                    |
           |              ^              |  Commands    |  Events            |
           |              |              |              |                    |
           |             +-+             |              |                    |
           |             |-|  Event      |              |                    |
           |             |-|  Queue      |              |                    |
           |             +-+             |              |                    |
           |              ^              |              |                    |
           |              |              |              |                    v
           +------------->+  Reactions   |              |
                          |              v              |                    ^
                    +-----+--------------+--------------+-----+              |
                    |                                         |              |
                    |                  Client                 |              |
                    |                                         |              |
                    |                                         |              |
                    +-----+--------------+--------------+-----+              |
                          |              |              ^                    |  SDK
                          v              |              |                    |  Layer
                         +-+             |              |                    |
              Animation  |-|             |  Commands    |  Events            |
                Queue    |-|             |              |                    |
                         +-+             |              |                    |
                          |              |              |                    |
                          v              v              |                    |
+-----------+       +-----+-----+  +-----+--------------+-----+              |
|           |       |           |  |                          |              |
|   Face    |       | Animation |  |        Connection        |              v
| Generator +------>+  Thread   |  |          Thread          |
|           |       |           |  |                          |              ^
+-----------+       +-----+-----+  +-----+--------------+-----+              |
                          |              |              ^                    |
                          +------------->+              |                    |
                                         |              |                    |
                                         v              |                    |
                                        +-+            +-+                   |
                              Outgoing  |-|            |-|  Incoming         |
                               Message  |-|            |-|   Message         |
                                Queue   +-+            +-+    Queue          |
                                         |              ^                    |
                                         v              |                    |  Connection
                                   +-----+-----+  +-----+-----+              |  Layer
                                   |           |  |           |              |
                                   |   Send    |  |  Receive  |              |
                                   |  Thread   |  |  Thread   |              |
                                   |           |  |           |              |
                                   +---------+-+  +--+--------+              |
                                             |       ^                       |
                                             |       |                       |
                                             |       |                       |
                                             v       |                       |
                                           +-+-------+-+                     |
                                           |           |                     |
                                           |    UDP    |                     |
                                           |   Socket  |                     |
                                           |           |                     |
                                           +-----------+                     |
                                                                             v
```

Connection Layer
----------------

The connection layer implements the Cozmo communication protocol.

The receive thread reads Cozmo protocol frames, encapsulated in UDP datagrams, from the UDP socket. It maintains
a receive window for incoming packets and sends a stream of incoming packets in the correct order over the incoming
message queue to the connection thread. The 1051-byte frame limit applies to engine-to-robot traffic.
The sender packs packets while their combined payload stays strictly below 1037 bytes (frame size below
1051 bytes). Robot-to-engine frames of 1414 bytes have been observed, so the default 2048-byte receive
buffer must remain large enough for at least 1414 bytes. When emulating the robot in server mode,
PyCozmo conservatively reuses the engine frame limit and does not emit 1414-byte frames.

The send thread reads a stream of outgoing packets from the outgoing message queue, builds Cozmo protocol frames
and sends them over the UDP socket. It maintains a send window and resends packets that are not acknowledged in time.
The oldest unacknowledged packet starts a 100 ms timeout at sequencing, which approximates its first
transmission in the same send-loop iteration. On expiry the sender retries the entire outstanding window,
oldest first. Each retry schedules the next batch 1/30 second (about 33.3 ms) from the current time.
A stalled loop skips missed retries without a catch-up burst.

A partial acknowledgment sets the deadline to the later of the new oldest packet's sequencing time
plus 100 ms and the last retry plus 1/30 second. An empty window cancels the timer. The timer limits
idle waits and never gates new traffic or stops.

On the client side, one reliable-window slot is reserved for `StopAllMotors`. A stop takes precedence
over unsent commands and discards queued motion and path commands that have not yet been sequenced.
Packets already sequenced are not removed or renumbered. If every slot is occupied, the pending stop
is sent when an acknowledgment makes room. Unacknowledged packets are retried, including when the
first transmission gets no acknowledgment. This improves stop delivery under load, but an
acknowledgment is not proof of physical motor state and an unresponsive link cannot guarantee a stop.
The application remains responsible for cancelling producers of further motion and authorizing resume.

The connection thread reads a stream of incoming packets from the incoming message queue and dispatches them to
registered handler functions. It sends ping packets on a regular basis to maintain connection with the robot. 


Client Layer (SDK)
------------------

The client layer provides access to robot on-board functions.

It allows sending commands and registering handler function for incoming packets and events.

It performs:
- camera image reconstruction
- display image encoding
- audio encoding
- animation and audio playback
- procedural face generation 

The animation controller synchronizes animations, audio playback, and image display. It works as a separate thread
that aims to send images and audio to the robot at 30 frames per second. All on-board function of the robot are
synchronized to this framerate, including images, audio playback, backpack and cube LED animations.


Application Layer
-----------------

The application layer implements high-level off-board functions:
- reactions and behaviors
- personality engine
- computer vision (CV) camera image processing

Events from the client layer are converted to reactions. The reaction thread reads events from its incoming event
queue and handles them appropriately. Reactions normally trigger behaviors.

The reaction thread also drives the personality engine and timers for activities and behaviors, once per second.
