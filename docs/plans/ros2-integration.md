# ROS 2 camera integration and SLAM replay

NeuraVac targets ROS 2 Jazzy on the Pi. Start with the existing LiDAR mapping
and navigation setup, connect the RGB stream to floor vision, then compare the
experimental mappers using recorded data.

| Reference | Role in NeuraVac |
| --- | --- |
| [SLAM Toolbox](https://github.com/SteveMacenski/slam_toolbox) | Existing 2D mapping baseline. It consumes `/scan` and owns `map → odom` during normal bringup. |
| [Nav2](https://github.com/ros-navigation/navigation2) | Existing navigation stack using the occupancy grid and TF. Verify a path with motion locked before any on-robot navigation trial. |
| [vision_opencv / cv_bridge](https://index.ros.org/p/cv_bridge/) | Feeds a raw ROS color image into the existing floor detector and dashboard previews. |
| [Orbbec](https://www.orbbec.com/) | Supplies color, registered depth, calibration and camera TF through its model-specific [ROS 2 driver](https://github.com/orbbec/OrbbecSDK_ROS2). |
| [RTAB-Map](https://introlab.github.io/rtabmap/) | RGB-D replay using NeuraVac's wheel-odometry TF and a depth-derived occupancy grid. [ROS 2 package](https://index.ros.org/p/rtabmap_launch/) |
| [Cartographer ROS](https://index.ros.org/p/cartographer_ros/) | 2D LiDAR and wheel-odometry replay for comparison against SLAM Toolbox. |

## 1. Bring up the Orbbec camera

Identify the model and firmware from the camera and select its supported Jazzy
driver branch, launch file, and depth-to-color registration settings from the
[Orbbec device table](https://github.com/orbbec/OrbbecSDK_ROS2#supported-devices).
Use the driver's color optical frame and calibrated color `CameraInfo`. Measure
the mounted camera pose relative to `base_link`, then publish that fixed
transform to the root of the driver's camera TF tree. Check the direction of
the optical frame in RViz and confirm that depth lines up with color at an
object boundary.

```bash
ros2 topic list -t
ros2 topic hz /camera/color/image_raw
ros2 topic echo /camera/color/camera_info --once
```

The example color topics depend on the driver namespace. Set `RGB_TOPIC`,
`DEPTH_TOPIC`, and `INFO_TOPIC` to the observed raw color, registered depth,
and color camera info topics. Pass the color topic to
the [standalone vision node](../../src/vision/README.md#use-color-images-from-a-ros-camera)
or launch vision and the dashboard together for a stationary check.

```bash
ros2 launch bringup robot.launch.py use_roomba:=false use_lidar:=false \
  vision_image_topic:="$RGB_TOPIC"
```

Check that the dashboard receives the preview and `/camera/detections`
reports valid frames with the camera's optical frame and capture timestamp.
Stop the camera stream to check that detections become invalid, then restart it.

## 2. Record inputs for replay

Follow [manual bringup](../../README.md#option-b-start-all-nodes-manually-via-ros2-launch)
with `use_slam:=false` and start the scan bridge in a second terminal. Match
the LiDAR mount settings used for live mapping. The default NeuraVac mount
is shown below.

```bash
ros2 run neuravac_mapping scan_bridge --ros-args -p lidar_yaw_rad:=1.5707963267948966
```

Use one manual loop with straight sections, corners, and a return to the
starting area. Record the ROS package versions, sensor rates and mounting
settings with the dataset.

```bash
# LiDAR-only recording. Use a fresh output name for each run.
ros2 bag record -o neuravac_lidar /scan /odom /tf /tf_static

# For a shared RGB-D and LiDAR recording, also record the observed camera topics.
ros2 bag record -o neuravac_rgbd /scan /odom /tf /tf_static \
  "$RGB_TOPIC" "$DEPTH_TOPIC" "$INFO_TOPIC"
```

Run one record command per session. Check it with `ros2 bag info`. The input
TF should contain `odom → base_link`, `base_link → lidar_link`, and the camera
mount tree for RGB-D data. Keep `map → odom` out of the recording so the mapper
under test owns that transform during replay.

## 3. Replay one mapper at a time

Use a Jazzy Linux host. Install `ros-jazzy-cartographer-ros` and
`ros-jazzy-rtabmap-slam` for the optional experiments, rebuild NeuraVac, and
source the workspace in each terminal. Set the same unused `ROS_DOMAIN_ID`
in every replay terminal, distinct from the live robot's domain.

Start one mapper, then run `ros2 bag play "$BAG" --clock` from another
terminal with `BAG` set to the recording path. Start a fresh mapper process
for each run and use the same playback rate for comparisons.

**SLAM Toolbox baseline**

```bash
# Run from the NeuraVac checkout.
ros2 launch slam_toolbox online_async_launch.py use_sim_time:=true \
  slam_params_file:="$PWD/src/neuravac_mapping/config/toolbox.yaml"
```

**Cartographer with 2D LiDAR**

```bash
ros2 launch neuravac_mapping cartographer_replay.launch.py
```

Cartographer takes the same `/scan` and `/odom` inputs and publishes a 5 cm
occupancy grid. The replay configuration uses wheel odometry and no IMU.

**RTAB-Map with RGB-D**

```bash
ros2 launch neuravac_mapping rtabmap_replay.launch.py \
  rgb_topic:="$RGB_TOPIC" depth_topic:="$DEPTH_TOPIC" \
  camera_info_topic:="$INFO_TOPIC" database_path:="$HOME/neuravac-rtabmap-run1.db"
```

Choose a new database filename for each independent run. RTAB-Map looks up
recorded wheel odometry via `odom → base_link`, pairs RGB, depth, and camera
info within 50 ms, and builds its occupancy grid from depth. RGB-D data from
the same run enables a route-matched comparison across all three mappers.

For each map, record time to first usable grid, interruptions in map or TF
updates, wall alignment after revisiting the start, and CPU and memory on the
same machine. Inspect `/map` and `ros2 run tf2_ros tf2_echo map base_link`.
On the live baseline, also confirm the dashboard map and a Nav2 global plan
with `enable_motion:=false`. These experiment launches start only mapper nodes.
