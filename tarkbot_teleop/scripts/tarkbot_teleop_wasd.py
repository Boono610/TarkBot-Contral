#!/usr/bin/env python

#################################################################################
# 自定义 WASD 键盘控制节点
# 基于 tarkbot_teleop_keyboard.py 改写
# 键位：W前进、S后退、A左转、D右转
#       R/F 调整线速度 (±0.1) ，T/G 调整角速度 (±0.2)
#       空格急停
#################################################################################

from __future__ import print_function
import rospy
from geometry_msgs.msg import Twist
import sys, select, termios, tty

# 控制提示信息
msg = """
WASD Keyboard Teleop for Tarkbot
---------------------------
    w : forward
    s : backward
    a : turn left (CCW)
    d : turn right (CW)

    r : increase linear speed by 0.1
    f : decrease linear speed by 0.1
    t : increase angular speed by 0.2
    g : decrease angular speed by 0.2

    space : emergency stop

    q : to quit
"""

# 按键 -> (linear_x, linear_y, linear_z, angular_z)
moveBindings = {
    'w': ( 1,  0, 0,  0),   # 前进
    's': (-1,  0, 0,  0),   # 后退
    'a': ( 0,  0, 0,  1),   # 左转（角速度正）
    'd': ( 0,  0, 0, -1),   # 右转（角速度负）
    ' ': ( 0,  0, 0,  0),   # 空格 -> 停止
}

# 速度调节映射（直接加减）
speedBindings = {
    'r': ('linear',  0.1),   # 增加线速度
    'f': ('linear', -0.1),   # 减少线速度
    't': ('angular', 0.2),   # 增加角速度
    'g': ('angular',-0.2),   # 减少角速度
}

def getKey():
    """非阻塞获取键盘单个字符"""
    tty.setraw(sys.stdin.fileno())
    select.select([sys.stdin], [], [], 0)
    key = sys.stdin.read(1)
    termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)
    return key

def vels(speed, turn):
    return "currently:\tspeed %.2f m/s\tturn %.2f rad/s" % (speed, turn)

if __name__ == "__main__":
    settings = termios.tcgetattr(sys.stdin)

    pub = rospy.Publisher('cmd_vel', Twist, queue_size=1)
    rospy.init_node('teleop_wasd')

    # 初始速度（可调参数）
    speed = rospy.get_param("~speed", 0.3)   # 线速度基值 (m/s)
    turn  = rospy.get_param("~turn",  0.5)   # 角速度基值 (rad/s)

    # 最小速度限制（避免减到负数）
    MIN_SPEED = 0.0
    MIN_TURN  = 0.0

    print(msg)
    print(vels(speed, turn))

    try:
        while not rospy.is_shutdown():
            key = getKey()

            if key in moveBindings:
                # 获取方向系数
                x, y, z, th = moveBindings[key]
                twist = Twist()
                twist.linear.x = x * speed
                twist.linear.y = y * speed
                twist.linear.z = z * speed
                twist.angular.z = th * turn
                pub.publish(twist)

            elif key in speedBindings:
                # 调整速度
                axis, delta = speedBindings[key]
                if axis == 'linear':
                    speed = max(MIN_SPEED, speed + delta)
                elif axis == 'angular':
                    turn = max(MIN_TURN, turn + delta)
                print(vels(speed, turn))

            elif key == 'q':
                # 按下 'q' 键退出
                break

            else:
                # 按下其他键不动作，但速度保持不变（原设计）
                # 若想按下其他键停止，可在此处发布零速度（但会干扰连续按键）
                pass

    except Exception as e:
        print(e)
    finally:
        # 退出前发布零速
        twist = Twist()
        twist.linear.x = 0
        twist.linear.y = 0
        twist.linear.z = 0
        twist.angular.x = 0
        twist.angular.y = 0
        twist.angular.z = 0
        pub.publish(twist)
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)