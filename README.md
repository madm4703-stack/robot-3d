# 3D Humanoid Robot

A humanoid robot built out of boxes and animated in real time, in a single Python file using only Tkinter. No OpenGL, no 3D library, no assets: the 4x4 matrix maths, the perspective projection and the drawing are all in the file.

![The robot](render.png)

Computer Graphics team project, six students. The deck in `robot-3d-slides.pptx` breaks the work down by source-line range; my part is described below.

## What it does

- A robot assembled from cuboids: head, neck, torso with a glowing chest core, two arms with elbows, two legs with knees and feet
- Each part has its own position, rotation and scale, and inherits its parent's transform, so the forearm follows the upper arm and the head follows the torso
- The head sways, the torso breathes, the chest core pulses, the two arms move with different transform patterns and the legs swing out of phase
- Drag to orbit the camera, wheel to zoom, `Space` to pause, `R` to reset
- Runs at 60 FPS by redrawing the canvas every frame

## How it works

- `identity`, `translate`, `scale`, `rot_x`, `rot_y`, `rot_z` build 4x4 matrices, and `mul` combines them, so a part's world matrix is parent x local
- Boxes are 8 corners and 6 faces; each face is projected to the screen with a focal length, and the faces are sorted back to front before drawing
- A floor and simple shadows sit under the robot to give the scene a ground plane

## Run it

```
python robot_3d.py
```

Needs Tkinter, which ships with the python.org installer on Windows. On Linux install `python3-tk` first.

## My part

The camera, the rendering and the application loop: source lines 365 to 497. That is the Tkinter window, canvas and the keyboard and mouse bindings, the camera's yaw, pitch and distance with zoom and reset, and the draw path that clears the canvas, draws the floor and the shadows, collects the robot's faces, depth-sorts them and draws them as polygons every frame.

## What is not real yet

- Flat colours with a single outline; no lighting model and no textures
- Depth sorting is a painter's algorithm, so two faces that interleave can be drawn in the wrong order from some angles
- The animation is a fixed set of sine motions, not a state machine
- No export to an image or a video from inside the program

## What I would improve

- Replace the painter's algorithm with a z-buffer over the canvas
- Add flat shading from a light direction so the box faces read apart
- Move the motion into a small keyframe list instead of sine functions in each part
- Add a record button that saves the frames and turns them into a GIF
