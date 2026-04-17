#include <cmath>
#include <memory>
#include <string>
#include <vector>

#include "geometry_msgs/msg/pose_stamped.hpp"
#include "nav2_msgs/action/follow_waypoints.hpp"
#include "rclcpp/rclcpp.hpp"
#include "rclcpp_action/rclcpp_action.hpp"

using FollowWaypoints = nav2_msgs::action::FollowWaypoints;
using GoalHandleFW = rclcpp_action::ClientGoalHandle<FollowWaypoints>;

class WaypointSender : public rclcpp::Node
{
public:
  WaypointSender()
  : Node("waypoint_sender")
  {
    // Wait for Nav2 to become active
    initial_pose_pub_ = this->create_publisher<geometry_msgs::msg::PoseStamped>(
      "initialpose", 10);

    fw_client_ = rclcpp_action::create_client<FollowWaypoints>(
      this, "follow_waypoints");

    timer_ = this->create_wall_timer(
      std::chrono::seconds(2),
      std::bind(&WaypointSender::on_timer, this));
  }

private:
  geometry_msgs::msg::PoseStamped create_pose(double x, double y, double yaw)
  {
    geometry_msgs::msg::PoseStamped pose;
    pose.header.frame_id = "map";
    pose.header.stamp = this->now();
    pose.pose.position.x = x;
    pose.pose.position.y = y;
    pose.pose.position.z = 0.0;
    pose.pose.orientation.z = std::sin(yaw / 2.0);
    pose.pose.orientation.w = std::cos(yaw / 2.0);
    return pose;
  }

  void on_timer()
  {
    // Run only once
    timer_->cancel();

    // Publish initial pose for AMCL
    auto initial_pose = create_pose(0.0, 0.0, 0.0);
    initial_pose_pub_->publish(initial_pose);
    RCLCPP_INFO(this->get_logger(), "Initial pose を送信しました");

    // Wait for follow_waypoints action server
    RCLCPP_INFO(this->get_logger(), "follow_waypoints アクションサーバーを待機中...");
    if (!fw_client_->wait_for_action_server(std::chrono::seconds(30))) {
      RCLCPP_ERROR(this->get_logger(), "follow_waypoints アクションサーバーが見つかりません");
      rclcpp::shutdown();
      return;
    }

    // Build waypoints — patrol the 4 corners of the 10x10m world
    std::vector<geometry_msgs::msg::PoseStamped> waypoints;
    waypoints.push_back(create_pose(1.5, 1.5, M_PI / 4));         // right-front
    waypoints.push_back(create_pose(-1.5, 1.5, 3 * M_PI / 4));    // left-front
    waypoints.push_back(create_pose(-1.5, -1.5, -3 * M_PI / 4));  // left-back
    waypoints.push_back(create_pose(1.5, -1.5, -M_PI / 4));       // right-back

    RCLCPP_INFO(
      this->get_logger(), "Waypoint巡回を開始します (%zu 地点)", waypoints.size());

    auto goal_msg = FollowWaypoints::Goal();
    goal_msg.poses = waypoints;

    auto send_goal_options = rclcpp_action::Client<FollowWaypoints>::SendGoalOptions();

    send_goal_options.feedback_callback =
      [this](GoalHandleFW::SharedPtr, const std::shared_ptr<const FollowWaypoints::Feedback> fb) {
        RCLCPP_INFO(
          this->get_logger(), "Waypoint %d に向かっています...",
          fb->current_waypoint);
      };

    send_goal_options.result_callback =
      [this](const GoalHandleFW::WrappedResult & result) {
        switch (result.code) {
          case rclcpp_action::ResultCode::SUCCEEDED:
            RCLCPP_INFO(this->get_logger(), "全Waypointの巡回が完了しました！");
            break;
          case rclcpp_action::ResultCode::ABORTED:
            RCLCPP_INFO(this->get_logger(), "巡回に失敗しました");
            break;
          case rclcpp_action::ResultCode::CANCELED:
            RCLCPP_INFO(this->get_logger(), "巡回がキャンセルされました");
            break;
          default:
            RCLCPP_INFO(this->get_logger(), "不明な結果コード");
            break;
        }
        rclcpp::shutdown();
      };

    fw_client_->async_send_goal(goal_msg, send_goal_options);
  }

  rclcpp::Publisher<geometry_msgs::msg::PoseStamped>::SharedPtr initial_pose_pub_;
  rclcpp_action::Client<FollowWaypoints>::SharedPtr fw_client_;
  rclcpp::TimerBase::SharedPtr timer_;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<WaypointSender>());
  rclcpp::shutdown();
  return 0;
}
