from setuptools import setup

package_name = 'mediapipe_pose'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ifl_admin',
    maintainer_email='ifl_admin@todo.todo',
    description='ROS2 package for body pose detection using MediaPipe',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'pose_detector = mediapipe_pose.pose_detector:main',
        ],
    },
)
